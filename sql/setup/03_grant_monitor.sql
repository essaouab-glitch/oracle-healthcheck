-- 03_grant_monitor.sql
-- Purpose : grant the minimum privilege (CREATE SESSION) to HC_MONITOR in the
--           CURRENT pluggable database.
-- Target  : Oracle AI Database 26ai (23.26.x).
-- Run by  : a DBA already connected INSIDE the target PDB (not CDB$ROOT or PDB$SEED).
-- Needs   : the right to grant CREATE SESSION and SELECT on the DBA_ views used
--           below (SYSDBA has both).
-- Scope   : READ grants on views are NOT in this file. They are added later,
--           one approved batch per indicator group, in separate files.
-- Errors  : 20001 not a user-created PDB    20004 confirmation mismatch
--           20041 account missing or not as expected
--           20042 a role is already granted 20043 final check failed
--           20044 another system privilege exists
-- Failure : GRANT commits at once. Nothing is revoked automatically.
SET DEFINE ON
SET ECHO OFF
SET VERIFY OFF
SET FEEDBACK ON
SET SERVEROUTPUT ON
WHENEVER OSERROR EXIT FAILURE
WHENEVER SQLERROR EXIT FAILURE

-- Safety checks before any change.
DECLARE
  l_name  VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CON_NAME');
  l_id    NUMBER := TO_NUMBER(SYS_CONTEXT('USERENV', 'CON_ID'));
  l_count PLS_INTEGER;
BEGIN
  IF l_id = 0 OR l_name IN ('CDB$ROOT', 'PDB$SEED') THEN
    RAISE_APPLICATION_ERROR(-20001, 'Connect to a user-created PDB first.');
  END IF;
  SELECT COUNT(*) INTO l_count FROM dba_users
   WHERE username = 'HC_MONITOR' AND account_status = 'OPEN'
     AND authentication_type = 'PASSWORD' AND read_only = 'YES'
     AND profile = 'HC_MONITOR_PROFILE';
  IF l_count <> 1 THEN
    RAISE_APPLICATION_ERROR(-20041, 'HC_MONITOR is missing or not as expected.');
  END IF;
  SELECT COUNT(*) INTO l_count FROM dba_role_privs WHERE grantee = 'HC_MONITOR';
  IF l_count <> 0 THEN
    RAISE_APPLICATION_ERROR(-20042, 'A role is already granted to HC_MONITOR.');
  END IF;
  SELECT COUNT(*) INTO l_count FROM dba_sys_privs
   WHERE grantee = 'HC_MONITOR' AND privilege <> 'CREATE SESSION';
  IF l_count <> 0 THEN
    RAISE_APPLICATION_ERROR(-20044, 'Another system privilege is already granted.');
  END IF;
  DBMS_OUTPUT.PUT_LINE('Target PDB: ' || l_name);
END;
/

ACCEPT confirm_pdb CHAR PROMPT 'Type the PDB name shown above to continue: '

BEGIN
  IF NVL(UPPER(q'~&confirm_pdb~'), '(none)') <> UPPER(SYS_CONTEXT('USERENV', 'CON_NAME')) THEN
    RAISE_APPLICATION_ERROR(-20004, 'Confirmation does not match the PDB name.');
  END IF;
END;
/

GRANT CREATE SESSION TO HC_MONITOR;

-- Check what was really stored.
DECLARE
  l_total PLS_INTEGER;
  l_login PLS_INTEGER;
  l_roles PLS_INTEGER;
BEGIN
  SELECT COUNT(*) INTO l_total FROM dba_sys_privs WHERE grantee = 'HC_MONITOR';
  SELECT COUNT(*) INTO l_login FROM dba_sys_privs
   WHERE grantee = 'HC_MONITOR' AND privilege = 'CREATE SESSION'
     AND admin_option = 'NO';
  SELECT COUNT(*) INTO l_roles FROM dba_role_privs WHERE grantee = 'HC_MONITOR';
  IF l_total <> 1 OR l_login <> 1 THEN
    RAISE_APPLICATION_ERROR(-20043, 'System privileges are not as expected.');
  END IF;
  IF l_roles <> 0 THEN
    RAISE_APPLICATION_ERROR(-20043, 'A role appeared on HC_MONITOR.');
  END IF;
END;
/

EXIT SUCCESS
