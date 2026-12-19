-- 05_create_monitor_role.sql
-- Creates the role HC_MONITOR_ROLE, gives it READ on the dictionary and V$ views that
-- the health-check indicators need, and grants the role to HC_MONITOR.
--
-- Run as a DBA connected inside the user-created PDB:
--   sqlplus / as sysdba
--   ALTER SESSION SET CONTAINER = FREEPDB1;
--   @05_create_monitor_role.sql
--
-- Least privilege: READ only (no SELECT ANY DICTIONARY, no DBA role, no V$SQL).
-- Nothing is deleted or revoked automatically. DDL commits at once, so after a failure
-- read the message, fix the cause and check the state by hand before running again.
--
-- Error codes: 20001 not in a user-created PDB, 20002 HC_MONITOR missing,
-- 20003 role already exists, 20004 confirmation does not match,
-- 20061 wrong object privileges on the role, 20062 role not granted or not default,
-- 20063 HC_MONITOR holds something other than CREATE SESSION and the role,
-- 20064 the role holds a system privilege.

WHENEVER SQLERROR EXIT FAILURE
SET SERVEROUTPUT ON SIZE UNLIMITED
SET VERIFY OFF
SET LINESIZE 120

DECLARE
  v_count NUMBER;
BEGIN
  IF TO_NUMBER(SYS_CONTEXT('USERENV', 'CON_ID')) <= 2 THEN
    RAISE_APPLICATION_ERROR(-20001, 'Connect to a user-created PDB first.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_users WHERE username = 'HC_MONITOR';
  IF v_count = 0 THEN
    RAISE_APPLICATION_ERROR(-20002, 'Account HC_MONITOR does not exist.');
  END IF;
  SELECT COUNT(*) INTO v_count FROM dba_roles WHERE role = 'HC_MONITOR_ROLE';
  IF v_count > 0 THEN
    RAISE_APPLICATION_ERROR(-20003, 'Role HC_MONITOR_ROLE already exists.');
  END IF;
END;
/

SELECT SYS_CONTEXT('USERENV', 'CON_NAME') AS current_pdb FROM dual;

ACCEPT confirm_pdb CHAR PROMPT 'Type the PDB name shown above to continue: '

BEGIN
  IF NVL(UPPER(q'~&confirm_pdb~'), '(none)') <> UPPER(SYS_CONTEXT('USERENV', 'CON_NAME')) THEN
    RAISE_APPLICATION_ERROR(-20004, 'Confirmation does not match the PDB name.');
  END IF;
END;
/

CREATE ROLE HC_MONITOR_ROLE NOT IDENTIFIED;

GRANT READ ON SYS.DBA_OBJECTS TO HC_MONITOR_ROLE;
GRANT READ ON SYS.DBA_TABLESPACE_USAGE_METRICS TO HC_MONITOR_ROLE;
GRANT READ ON SYS.DBA_USERS TO HC_MONITOR_ROLE;
GRANT READ ON SYS.V_$SESSION TO HC_MONITOR_ROLE;
GRANT READ ON SYS.V_$PROCESS TO HC_MONITOR_ROLE;
GRANT READ ON SYS.V_$PARAMETER TO HC_MONITOR_ROLE;
GRANT READ ON SYS.V_$INSTANCE TO HC_MONITOR_ROLE;
GRANT READ ON SYS.V_$PDBS TO HC_MONITOR_ROLE;

GRANT HC_MONITOR_ROLE TO HC_MONITOR;

DECLARE
  v_all   NUMBER;
  v_read  NUMBER;
  v_other NUMBER;
BEGIN
  SELECT COUNT(*), COUNT(CASE WHEN privilege = 'READ' AND owner = 'SYS' THEN 1 END)
    INTO v_all, v_read
    FROM dba_tab_privs WHERE grantee = 'HC_MONITOR_ROLE';
  IF v_all <> 8 OR v_read <> 8 THEN
    RAISE_APPLICATION_ERROR(-20061, 'HC_MONITOR_ROLE must hold exactly 8 READ privileges.');
  END IF;

  SELECT COUNT(*) INTO v_read FROM dba_role_privs
   WHERE grantee = 'HC_MONITOR' AND granted_role = 'HC_MONITOR_ROLE' AND default_role = 'YES';
  SELECT COUNT(*) INTO v_all FROM dba_role_privs WHERE grantee = 'HC_MONITOR';
  IF v_read <> 1 OR v_all <> 1 THEN
    RAISE_APPLICATION_ERROR(-20062, 'HC_MONITOR must hold only HC_MONITOR_ROLE, as a default role.');
  END IF;

  SELECT COUNT(*) INTO v_read FROM dba_sys_privs
   WHERE grantee = 'HC_MONITOR' AND privilege = 'CREATE SESSION';
  SELECT COUNT(*) INTO v_all FROM dba_sys_privs WHERE grantee = 'HC_MONITOR';
  SELECT COUNT(*) INTO v_other FROM dba_tab_privs WHERE grantee = 'HC_MONITOR';
  IF v_read <> 1 OR v_all <> 1 OR v_other <> 0 THEN
    RAISE_APPLICATION_ERROR(-20063, 'HC_MONITOR must hold only CREATE SESSION and the role.');
  END IF;

  SELECT COUNT(*) INTO v_all FROM dba_sys_privs WHERE grantee = 'HC_MONITOR_ROLE';
  IF v_all <> 0 THEN
    RAISE_APPLICATION_ERROR(-20064, 'HC_MONITOR_ROLE must hold no system privilege.');
  END IF;
  DBMS_OUTPUT.PUT_LINE('All checks passed.');
END;
/

SELECT table_name, privilege FROM dba_tab_privs
 WHERE grantee = 'HC_MONITOR_ROLE' ORDER BY table_name;

EXIT
