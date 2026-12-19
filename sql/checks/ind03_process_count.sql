-- Indicator : IND-03 Session and process utilization
-- Purpose   : number of server processes.
-- Grant     : READ on SYS.V_$PROCESS
-- Columns   : n
SELECT COUNT(*) AS n FROM sys.v_$process;
