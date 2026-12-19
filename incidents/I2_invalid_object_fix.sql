-- I2_invalid_object_fix.sql
-- Fixes incident I2: recreates the dropped table and recompiles the view of HC_TEST.
-- Usage (from the project root):
--   docker exec -i oracle-free sqlplus -S / as sysdba < incidents/I2_invalid_object_fix.sql
-- Error codes: 20001 not in FREEPDB1, 20013 the view is missing or the table already exists.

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
  SELECT COUNT(*) INTO v_count FROM dba_objects
   WHERE owner = 'HC_TEST' AND object_name = 'HC_VIEW' AND status = 'INVALID';
  IF v_count <> 1 THEN
    RAISE_APPLICATION_ERROR(-20013, 'The invalid view HC_TEST.HC_VIEW was not found.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_objects WHERE owner = 'HC_TEST' AND object_name = 'HC_BASE';
  IF v_count > 0 THEN
    RAISE_APPLICATION_ERROR(-20013, 'The table HC_TEST.HC_BASE already exists.');
  END IF;
END;
/

CREATE TABLE hc_test.hc_base (id NUMBER);
ALTER VIEW hc_test.hc_view COMPILE;

SELECT object_name, object_type, status FROM dba_objects WHERE owner = 'HC_TEST' ORDER BY object_name;
EXIT
