-- Indicator : IND-05 Locked or expiring accounts
-- Purpose   : status and days before expiry of every non Oracle-maintained account.
--             The expiry window is applied in Python (it is configurable).
-- Grant     : READ on SYS.DBA_USERS
-- Columns   : username, account_status, days_left
SELECT username, account_status, (expiry_date - SYSDATE) AS days_left
  FROM sys.dba_users
 WHERE oracle_maintained = 'N';
