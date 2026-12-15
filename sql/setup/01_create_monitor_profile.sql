-- 01_create_monitor_profile.sql
-- Purpose : create HC_MONITOR_PROFILE in the CURRENT pluggable database.
-- Target  : Oracle AI Database 26ai (23.26.x).
-- Run by  : a DBA already connected INSIDE the target PDB (not CDB$ROOT or PDB$SEED).
-- Needs   : CREATE PROFILE and SELECT on DBA_PROFILES and V$PARAMETER (SYSDBA has all).
-- Limits  : lifetime chosen at the prompt (1 to 365 days, default 180); grace 14 days;
--           20 failed logins; lock 1 day; 10 sessions. Limits not listed here
--           (for example password complexity) come from the DEFAULT profile.
-- Note    : SESSIONS_PER_USER is enforced only when RESOURCE_LIMIT is TRUE.
--           The script warns but never changes this parameter.
-- Errors  : 20001 not a user-created PDB   20003 invalid lifetime
--           20004 confirmation mismatch    20012 profile already exists
--           20031 limits not as expected
-- Failure : DDL commits at once. Nothing is dropped automatically.
SET DEFINE ON
SET ECHO OFF
SET VERIFY OFF
SET FEEDBACK ON
SET SERVEROUTPUT ON
WHENEVER OSERROR EXIT FAILURE
WHENEVER SQLERROR EXIT FAILURE

ACCEPT password_life_days NUMBER DEFAULT '180' PROMPT 'Password lifetime in days [180]: '

-- Safety checks before any change.
DECLARE
  l_days  NUMBER := &password_life_days;
  l_name  VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CON_NAME');
  l_id    NUMBER := TO_NUMBER(SYS_CONTEXT('USERENV', 'CON_ID'));
  l_count PLS_INTEGER;
  l_limit v$parameter.value%TYPE;
BEGIN
  IF l_id = 0 OR l_name IN ('CDB$ROOT', 'PDB$SEED') THEN
    RAISE_APPLICATION_ERROR(-20001, 'Connect to a user-created PDB first.');
  END IF;
  IF l_days <> TRUNC(l_days) OR l_days NOT BETWEEN 1 AND 365 THEN
    RAISE_APPLICATION_ERROR(-20003, 'Lifetime must be an integer from 1 to 365.');
  END IF;
  SELECT COUNT(*) INTO l_count FROM dba_profiles p
   WHERE p.profile = 'HC_MONITOR_PROFILE';
  IF l_count > 0 THEN
    RAISE_APPLICATION_ERROR(-20012, 'Profile HC_MONITOR_PROFILE already exists.');
  END IF;
  SELECT value INTO l_limit FROM v$parameter WHERE name = 'resource_limit';
  IF UPPER(l_limit) <> 'TRUE' THEN
    DBMS_OUTPUT.PUT_LINE('WARNING: RESOURCE_LIMIT is ' || l_limit ||
      ', so SESSIONS_PER_USER will not be enforced.');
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

CREATE PROFILE HC_MONITOR_PROFILE LIMIT
  PASSWORD_LIFE_TIME &password_life_days
  PASSWORD_GRACE_TIME 14
  FAILED_LOGIN_ATTEMPTS 20
  PASSWORD_LOCK_TIME 1
  SESSIONS_PER_USER 10;

-- Check what was really stored.
DECLARE
  l_count PLS_INTEGER;
BEGIN
  SELECT COUNT(*) INTO l_count FROM dba_profiles p
   WHERE p.profile = 'HC_MONITOR_PROFILE'
     AND (   (p.resource_name = 'PASSWORD_LIFE_TIME'    AND p.limit = TO_CHAR(&password_life_days))
          OR (p.resource_name = 'PASSWORD_GRACE_TIME'   AND p.limit = '14')
          OR (p.resource_name = 'FAILED_LOGIN_ATTEMPTS' AND p.limit = '20')
          OR (p.resource_name = 'PASSWORD_LOCK_TIME'    AND p.limit = '1')
          OR (p.resource_name = 'SESSIONS_PER_USER'     AND p.limit = '10'));
  IF l_count <> 5 THEN
    RAISE_APPLICATION_ERROR(-20031, 'Profile limits are not as expected.');
  END IF;
END;
/

EXIT SUCCESS
