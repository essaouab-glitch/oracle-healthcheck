-- I3_account_lock_inject.sql
-- Injects incident I3: locks the test account HC_TEST. The monitoring account is not touched.
-- Usage (from the project root):
--   docker exec -i oracle-free sqlplus -S / as sysdba < incidents/I3_account_lock_inject.sql
-- Error codes: 20001 not in FREEPDB1, 20021 HC_TEST is missing or not OPEN.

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
   WHERE username = 'HC_TEST' AND account_status = 'OPEN';
  IF v_count <> 1 THEN
    RAISE_APPLICATION_ERROR(-20021, 'HC_TEST is missing or not OPEN.');
  END IF;
END;
/

ALTER USER hc_test ACCOUNT LOCK;

SELECT username, account_status FROM dba_users WHERE username IN ('HC_TEST', 'HC_MONITOR') ORDER BY username;
EXIT
