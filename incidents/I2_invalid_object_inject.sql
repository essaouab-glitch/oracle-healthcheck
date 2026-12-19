-- I2_invalid_object_inject.sql
-- Injects incident I2: one INVALID view in the schema of the test account HC_TEST.
-- A view is created on a table, then the table is dropped: Oracle marks the view INVALID.
-- Only objects of HC_TEST are touched. Usage (from the project root):
--   docker exec -i oracle-free sqlplus -S / as sysdba < incidents/I2_invalid_object_inject.sql
-- Error codes: 20001 not in FREEPDB1, 20011 HC_TEST missing, 20012 HC_TEST already owns objects.

WHENEVER SQLERROR EXIT FAILURE
SET LINESIZE 120
COLUMN object_name FORMAT A20
ALTER SESSION SET CONTAINER = FREEPDB1;

DECLARE
  v_count NUMBER;
BEGIN
  IF SYS_CONTEXT('USERENV', 'CON_NAME') <> 'FREEPDB1' THEN
    RAISE_APPLICATION_ERROR(-20001, 'This script must run inside FREEPDB1.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_users WHERE username = 'HC_TEST';
  IF v_count = 0 THEN
    RAISE_APPLICATION_ERROR(-20011, 'Account HC_TEST does not exist.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_objects WHERE owner = 'HC_TEST';
  IF v_count > 0 THEN
    RAISE_APPLICATION_ERROR(-20012, 'HC_TEST already owns objects.');
  END IF;
END;
/

CREATE TABLE hc_test.hc_base (id NUMBER);
CREATE VIEW hc_test.hc_view AS SELECT id FROM hc_test.hc_base;
DROP TABLE hc_test.hc_base PURGE;

SELECT object_name, object_type, status FROM dba_objects WHERE owner = 'HC_TEST' ORDER BY object_name;
EXIT
