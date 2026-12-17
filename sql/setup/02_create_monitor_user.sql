-- 02_create_monitor_user.sql
-- Purpose : create the READ ONLY account HC_MONITOR in the CURRENT pluggable
--           database, using the profile made by 01_create_monitor_profile.sql.
--           Grants nothing.
-- Target  : Oracle AI Database 26ai (23.26.x). READ ONLY users need 23ai or later.
-- Run by  : a DBA already connected INSIDE the target PDB (not CDB$ROOT or PDB$SEED).
-- Needs   : CREATE USER, ALTER USER (for PASSWORD) and SELECT on the DBA_ views
--           used below (SYSDBA has all of them).
-- Password: typed with the PASSWORD command, never stored in a file. Avoid a double
--           quote or a backslash: the project .env helper refuses them.
-- Errors  : 20001 not a user-created PDB    20002 Oracle too old
--           20004 confirmation mismatch     20011 user already exists
--           20013 profile not found         20021 password not set
--           20022 not READ ONLY             20023 account not OPEN
--           20024 wrong profile
-- Failure : DDL commits at once. Nothing is dropped automatically.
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
  SELECT COUNT(*) INTO l_count FROM dba_tab_columns
   WHERE owner = 'SYS' AND table_name = 'DBA_USERS' AND column_name = 'READ_ONLY';
  IF l_count = 0 THEN
    RAISE_APPLICATION_ERROR(-20002, 'READ ONLY users need Oracle 23ai or later.');
  END IF;
  SELECT COUNT(*) INTO l_count FROM dba_users WHERE username = 'HC_MONITOR';
  IF l_count > 0 THEN
    RAISE_APPLICATION_ERROR(-20011, 'User HC_MONITOR already exists.');
  END IF;
  SELECT COUNT(*) INTO l_count FROM dba_profiles p
   WHERE p.profile = 'HC_MONITOR_PROFILE';
  IF l_count = 0 THEN
    RAISE_APPLICATION_ERROR(-20013, 'Profile HC_MONITOR_PROFILE not found: run 01 first.');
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

CREATE USER HC_MONITOR NO AUTHENTICATION PROFILE HC_MONITOR_PROFILE READ ONLY;

-- Typed interactively, never written in a file.
PASSWORD HC_MONITOR

-- WHENEVER SQLERROR does not cover SQL*Plus commands: check the result.
DECLARE
  l_auth    dba_users.authentication_type%TYPE;
  l_ro      dba_users.read_only%TYPE;
  l_status  dba_users.account_status%TYPE;
  l_profile dba_users.profile%TYPE;
BEGIN
  SELECT authentication_type, read_only, account_status, profile
    INTO l_auth, l_ro, l_status, l_profile
    FROM dba_users WHERE username = 'HC_MONITOR';
  IF NVL(l_auth, 'NONE') <> 'PASSWORD' THEN
    RAISE_APPLICATION_ERROR(-20021, 'Password was not set.');
  END IF;
  IF NVL(l_ro, 'NO') <> 'YES' THEN
    RAISE_APPLICATION_ERROR(-20022, 'HC_MONITOR is not READ ONLY.');
  END IF;
  IF NVL(l_status, 'UNKNOWN') <> 'OPEN' THEN
    RAISE_APPLICATION_ERROR(-20023, 'HC_MONITOR is not OPEN.');
  END IF;
  IF NVL(l_profile, 'NONE') <> 'HC_MONITOR_PROFILE' THEN
    RAISE_APPLICATION_ERROR(-20024, 'HC_MONITOR has the wrong profile.');
  END IF;
END;
/

EXIT SUCCESS
