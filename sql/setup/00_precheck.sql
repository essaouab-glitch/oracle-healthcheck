-- 00_precheck.sql : READ-ONLY checks before creating the project accounts.
-- Run as SYSDBA inside the container (OS authentication).
SET PAGESIZE 100 LINESIZE 200 FEEDBACK OFF VERIFY OFF
COL name FORMAT A30
COL value FORMAT A20
COL username FORMAT A24
COL profile FORMAT A24
COL limit FORMAT A20
COL resource_name FORMAT A26

PROMPT === PDB STATE ===
SELECT name, open_mode FROM v$pdbs WHERE name = 'FREEPDB1';
ALTER SESSION SET CONTAINER = FREEPDB1;

PROMPT === EXISTING HC_ USERS (expect none) ===
SELECT username FROM dba_users WHERE username LIKE 'HC\_%' ESCAPE '\';

PROMPT === EXISTING HC_ PROFILES (expect none) ===
SELECT DISTINCT profile FROM dba_profiles WHERE profile LIKE 'HC\_%' ESCAPE '\';

PROMPT === DEFAULT PROFILE: password verify function and sessions per user ===
SELECT resource_name, limit FROM dba_profiles
WHERE profile = 'DEFAULT' AND resource_name IN ('PASSWORD_VERIFY_FUNCTION','SESSIONS_PER_USER');

PROMPT === RESOURCE_LIMIT PARAMETER ===
SELECT name, value FROM v$parameter WHERE name = 'resource_limit';

PROMPT === USERS TABLESPACE SIZE (MB) ===
SELECT tablespace_name, ROUND(SUM(bytes)/1024/1024) AS mb
FROM dba_data_files WHERE tablespace_name = 'USERS' GROUP BY tablespace_name;
EXIT
