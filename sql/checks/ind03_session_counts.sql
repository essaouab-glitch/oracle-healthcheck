-- Indicator : IND-03 Session and process utilization
-- Purpose   : all sessions (the limit counts background ones) and user sessions.
-- Grant     : READ on SYS.V_$SESSION
-- Columns   : total, users
SELECT COUNT(*) AS total,
       COUNT(CASE WHEN type = 'USER' THEN 1 END) AS users
  FROM sys.v_$session;
