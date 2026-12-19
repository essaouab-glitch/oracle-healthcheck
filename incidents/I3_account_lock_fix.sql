-- I3_account_lock_fix.sql
-- Fixes incident I3: unlocks the test account HC_TEST.
-- Usage (from the project root):
--   docker exec -i oracle-free sqlplus -S / as sysdba < incidents/I3_account_lock_fix.sql
-- Error codes: 20001 not in FREEPDB1, 20022 HC_TEST is not locked.

WHENEVER SQLERROR EXIT FAILURE
SET LINESIZE 120
COLUMN username FORMAT A12
COLUMN account_status FORMAT A20
ALTER SESSION SET CONTAINER = FREEPDB1;

DECLARE
  v_count NUMBER;
BEGIN
  IF SYS_CONTEXT('USERENV', 'CON_NAME') <> 'FREEPDB1' THEN
    RAISE_APPLICATION_ERROR(-20001, 'This script must run inside FREEPDB1.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_users
   WHERE username = 'HC_TEST' AND account_status LIKE '%LOCKED%';
  IF v_count <> 1 THEN
    RAISE_APPLICATION_ERROR(-20022, 'HC_TEST is not locked.');
  END IF;
END;
/

ALTER USER hc_test ACCOUNT UNLOCK;

SELECT username, account_status FROM dba_users WHERE username IN ('HC_TEST', 'HC_MONITOR') ORDER BY username;
EXIT
