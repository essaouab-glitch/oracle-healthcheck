-- Indicator : IND-07 Long-running queries
-- Purpose   : active user sessions and the duration of their current call.
--             The monitoring session is excluded. The SQL text is not read (no READ
--             grant on V$SQL, least privilege): the SQL_ID is enough to investigate.
-- Grant     : READ on SYS.V_$SESSION
-- Columns   : sid, username, last_call_et, sql_id
SELECT sid, username, last_call_et, sql_id
  FROM sys.v_$session
 WHERE type = 'USER'
   AND status = 'ACTIVE'
   AND sid <> TO_NUMBER(SYS_CONTEXT('USERENV', 'SID'));
