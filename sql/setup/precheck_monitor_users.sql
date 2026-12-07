-- Project: Oracle Health Check
-- Purpose: Read-only pre-check before creating monitoring accounts.
-- Target PDB: FREEPDB1

WHENEVER SQLERROR EXIT SQL.SQLCODE
SET PAGESIZE 100
SET LINESIZE 200
SET FEEDBACK ON

ALTER SESSION SET CONTAINER = FREEPDB1;

PROMPT === Existing HC Users ===
SELECT username, account_status, profile, default_tablespace
FROM dba_users
WHERE username LIKE 'HC\_%' ESCAPE '\'
ORDER BY username;

PROMPT === Existing HC Profiles ===
SELECT DISTINCT profile
FROM dba_profiles
WHERE profile LIKE 'HC\_%' ESCAPE '\'
ORDER BY profile;

PROMPT === Resource Parameters ===
SELECT name, value
FROM v$parameter
WHERE name IN ('resource_limit', 'processes', 'sessions')
ORDER BY name;

PROMPT === USERS Tablespace ===
SELECT tablespace_name, status, contents
FROM dba_tablespaces
WHERE tablespace_name = 'USERS';

SELECT file_name,
       ROUND(bytes / 1024 / 1024, 2) AS size_mb,
       autoextensible
FROM dba_data_files
WHERE tablespace_name = 'USERS';

EXIT;
