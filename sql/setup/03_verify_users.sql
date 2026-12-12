-- 03_verify_users.sql : READ-ONLY verification of the project accounts.
SET PAGESIZE 100 LINESIZE 200 FEEDBACK OFF VERIFY OFF
COL username FORMAT A20
COL account_status FORMAT A16
COL profile FORMAT A22
COL default_tablespace FORMAT A12
COL grantee FORMAT A12
COL privilege FORMAT A24
COL granted_role FORMAT A24
COL owner FORMAT A12
COL table_name FORMAT A24
COL tablespace_name FORMAT A12
COL resource_name FORMAT A22
COL limit FORMAT A12
ALTER SESSION SET CONTAINER = FREEPDB1;

PROMPT === PROJECT USERS ===
SELECT username, account_status, profile, default_tablespace
FROM dba_users WHERE username LIKE 'HC\_%' ESCAPE '\' ORDER BY 1;

PROMPT === SYSTEM PRIVILEGES ===
SELECT grantee, privilege FROM dba_sys_privs WHERE grantee LIKE 'HC\_%' ESCAPE '\' ORDER BY 1,2;

PROMPT === ROLES GRANTED (expect none) ===
SELECT grantee, granted_role FROM dba_role_privs WHERE grantee LIKE 'HC\_%' ESCAPE '\';

PROMPT === OBJECT PRIVILEGES (expect none) ===
SELECT grantee, owner, table_name, privilege FROM dba_tab_privs WHERE grantee LIKE 'HC\_%' ESCAPE '\';

PROMPT === QUOTAS (bytes) ===
SELECT username, tablespace_name, max_bytes FROM dba_ts_quotas WHERE username LIKE 'HC\_%' ESCAPE '\';

PROMPT === PROFILE LIMITS ===
SELECT profile, resource_name, limit FROM dba_profiles
WHERE profile LIKE 'HC\_%' ESCAPE '\' AND resource_name IN ('PASSWORD_LIFE_TIME','SESSIONS_PER_USER')
ORDER BY 1,2;

PROMPT === ALL NON-ORACLE USERS (nothing else changed) ===
SELECT username FROM dba_users WHERE oracle_maintained = 'N' ORDER BY 1;
EXIT
