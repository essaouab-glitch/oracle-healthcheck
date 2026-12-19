-- 01_create_test_user.sql
-- Creates HC_TEST, a disposable account used only to inject test incidents.
-- It is created NO AUTHENTICATION: nobody can log in with it and it has no password.
-- A DBA creates or drops objects in its schema. It holds no privilege at all.
--
-- Usage (from the project root):
--   docker exec -i oracle-free sqlplus -S / as sysdba < sql/test_env/01_create_test_user.sql
--
-- Error codes: 20001 not in FREEPDB1, 20002 HC_TEST already exists, 20003 tablespace USERS missing.
-- The script changes nothing else and deletes nothing. See 99_drop_test_user.sql to remove it.

WHENEVER SQLERROR EXIT FAILURE
SET SERVEROUTPUT ON
SET LINESIZE 120
ALTER SESSION SET CONTAINER = FREEPDB1;

DECLARE
  v_count NUMBER;
BEGIN
  IF SYS_CONTEXT('USERENV', 'CON_NAME') <> 'FREEPDB1' THEN
    RAISE_APPLICATION_ERROR(-20001, 'This script must run inside FREEPDB1.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_users WHERE username = 'HC_TEST';
  IF v_count > 0 THEN
    RAISE_APPLICATION_ERROR(-20002, 'Account HC_TEST already exists.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_tablespaces WHERE tablespace_name = 'USERS';
  IF v_count = 0 THEN
    RAISE_APPLICATION_ERROR(-20003, 'Tablespace USERS does not exist.');
  END IF;
END;
/

CREATE USER hc_test NO AUTHENTICATION DEFAULT TABLESPACE users QUOTA 1M ON users;

SELECT username, account_status, authentication_type FROM dba_users WHERE username = 'HC_TEST';
EXIT
