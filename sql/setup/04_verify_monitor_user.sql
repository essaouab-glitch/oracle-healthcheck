-- 04_verify_monitor_user.sql
-- Purpose : READ-ONLY, independent check of HC_MONITOR_PROFILE and HC_MONITOR
--           in the CURRENT pluggable database. It changes nothing.
-- Target  : Oracle AI Database 26ai (23.26.x).
-- Run by  : a DBA already connected INSIDE the target PDB (not CDB$ROOT or PDB$SEED).
-- Needs   : SELECT on the DBA_ and V$ views used below (SYSDBA has all of them).
-- Result  : one PASS or FAIL line per check. Any FAIL ends the script with an error,
--           so the exit code can be used by an automated step.
-- Scope   : privileges granted to PUBLIC are not checked.
-- Approved: l_expected lists the object privileges that may exist (OWNER.OBJECT).
--           It is empty for now. Add one entry per READ grant approved later.
-- Errors  : 20001 not a user-created PDB    20051 HC_MONITOR does not exist
--           20052 at least one check failed
SET DEFINE ON
SET ECHO OFF
SET VERIFY OFF
SET FEEDBACK OFF
SET SERVEROUTPUT ON
WHENEVER OSERROR EXIT FAILURE
WHENEVER SQLERROR EXIT FAILURE

DECLARE
  l_expected SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST();
  l_failures PLS_INTEGER := 0;
  l_count    PLS_INTEGER;
  l_name     VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CON_NAME');
  l_id       NUMBER := TO_NUMBER(SYS_CONTEXT('USERENV', 'CON_ID'));
  l_status   dba_users.account_status%TYPE;
  l_auth     dba_users.authentication_type%TYPE;
  l_ro       dba_users.read_only%TYPE;
  l_profile  dba_users.profile%TYPE;
  l_expiry   dba_users.expiry_date%TYPE;
  l_life     dba_profiles.limit%TYPE;
  l_resource v$parameter.value%TYPE;

  PROCEDURE check_that(p_label IN VARCHAR2, p_ok IN BOOLEAN) IS
  BEGIN
    IF p_ok THEN
      DBMS_OUTPUT.PUT_LINE('PASS  ' || p_label);
    ELSE
      DBMS_OUTPUT.PUT_LINE('FAIL  ' || p_label);
      l_failures := l_failures + 1;
    END IF;
  END;

  FUNCTION profile_limit(p_resource IN VARCHAR2) RETURN VARCHAR2 IS
    l_value dba_profiles.limit%TYPE;
  BEGIN
    SELECT p.limit INTO l_value FROM dba_profiles p
     WHERE p.profile = 'HC_MONITOR_PROFILE' AND p.resource_name = p_resource;
    RETURN l_value;
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      RETURN NULL;
  END;
BEGIN
  IF l_id = 0 OR l_name IN ('CDB$ROOT', 'PDB$SEED') THEN
    RAISE_APPLICATION_ERROR(-20001, 'Connect to a user-created PDB first.');
  END IF;
  DBMS_OUTPUT.PUT_LINE('Target PDB: ' || l_name);

  SELECT COUNT(*) INTO l_count FROM dba_users WHERE username = 'HC_MONITOR';
  IF l_count = 0 THEN
    RAISE_APPLICATION_ERROR(-20051, 'User HC_MONITOR does not exist.');
  END IF;

  SELECT account_status, authentication_type, read_only, profile, expiry_date
    INTO l_status, l_auth, l_ro, l_profile, l_expiry
    FROM dba_users WHERE username = 'HC_MONITOR';
  DBMS_OUTPUT.PUT_LINE('INFO  account status: ' || l_status ||
    ', password expiry: ' || NVL(TO_CHAR(l_expiry, 'YYYY-MM-DD'), 'none'));

  check_that('account status is OPEN', l_status = 'OPEN');
  check_that('authentication is PASSWORD', l_auth = 'PASSWORD');
  check_that('account is READ ONLY', l_ro = 'YES');
  check_that('profile is HC_MONITOR_PROFILE', l_profile = 'HC_MONITOR_PROFILE');

  l_life := profile_limit('PASSWORD_LIFE_TIME');
  check_that('password lifetime is a number from 1 to 365',
    l_life IS NOT NULL AND REGEXP_LIKE(l_life, '^[0-9]+$')
    AND TO_NUMBER(l_life) BETWEEN 1 AND 365);
  check_that('password grace time is 14', profile_limit('PASSWORD_GRACE_TIME') = '14');
  check_that('failed login attempts is 20', profile_limit('FAILED_LOGIN_ATTEMPTS') = '20');
  check_that('password lock time is 1', profile_limit('PASSWORD_LOCK_TIME') = '1');
  check_that('sessions per user is 10', profile_limit('SESSIONS_PER_USER') = '10');

  SELECT COUNT(*) INTO l_count FROM dba_sys_privs WHERE grantee = 'HC_MONITOR';
  check_that('exactly one system privilege', l_count = 1);
  SELECT COUNT(*) INTO l_count FROM dba_sys_privs
   WHERE grantee = 'HC_MONITOR' AND privilege = 'CREATE SESSION'
     AND admin_option = 'NO';
  check_that('that privilege is CREATE SESSION without admin option', l_count = 1);
  SELECT COUNT(*) INTO l_count FROM dba_role_privs WHERE grantee = 'HC_MONITOR';
  check_that('no role granted', l_count = 0);

  SELECT COUNT(*) INTO l_count FROM dba_tab_privs WHERE grantee = 'HC_MONITOR';
  check_that('object privileges match the approved list', l_count = l_expected.COUNT);
  SELECT COUNT(*) INTO l_count FROM dba_tab_privs t
   WHERE t.grantee = 'HC_MONITOR'
     AND (t.privilege <> 'READ' OR t.grantable <> 'NO'
          OR t.owner || '.' || t.table_name NOT IN
             (SELECT column_value FROM TABLE(l_expected)));
  check_that('every object privilege is an approved READ, not grantable', l_count = 0);

  SELECT COUNT(*) INTO l_count FROM dba_col_privs WHERE grantee = 'HC_MONITOR';
  check_that('no column privilege', l_count = 0);
  SELECT COUNT(*) INTO l_count FROM dba_schema_privs WHERE grantee = 'HC_MONITOR';
  check_that('no schema privilege', l_count = 0);
  SELECT COUNT(*) INTO l_count FROM v$pwfile_users WHERE username = 'HC_MONITOR';
  check_that('no administrative privilege', l_count = 0);
  SELECT COUNT(*) INTO l_count FROM proxy_users
   WHERE proxy = 'HC_MONITOR' OR client = 'HC_MONITOR';
  check_that('no proxy relation', l_count = 0);
  SELECT COUNT(*) INTO l_count FROM dba_ts_quotas WHERE username = 'HC_MONITOR';
  check_that('no tablespace quota', l_count = 0);
  SELECT COUNT(*) INTO l_count FROM dba_objects WHERE owner = 'HC_MONITOR';
  check_that('owns no object', l_count = 0);

  SELECT value INTO l_resource FROM v$parameter WHERE name = 'resource_limit';
  IF UPPER(l_resource) <> 'TRUE' THEN
    DBMS_OUTPUT.PUT_LINE('WARN  RESOURCE_LIMIT is ' || l_resource ||
      ': SESSIONS_PER_USER is not enforced.');
  END IF;

  IF l_failures > 0 THEN
    RAISE_APPLICATION_ERROR(-20052, l_failures || ' check(s) failed.');
  END IF;
  DBMS_OUTPUT.PUT_LINE('All checks passed.');
END;
/

EXIT SUCCESS
