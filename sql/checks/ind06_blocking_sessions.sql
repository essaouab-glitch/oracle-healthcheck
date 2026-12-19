-- Indicator : IND-06 Blocking sessions
-- Purpose   : user sessions that wait for another session, and for how long.
-- Grant     : READ on SYS.V_$SESSION
-- Columns   : sid, blocking_session, seconds_in_wait, username
SELECT sid, blocking_session, seconds_in_wait, username
  FROM sys.v_$session
 WHERE type = 'USER'
   AND blocking_session IS NOT NULL;
