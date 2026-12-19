-- Indicator : IND-01 Database availability
-- Purpose   : state of the instance (OPEN, MOUNTED, ...).
-- Grant     : READ on SYS.V_$INSTANCE
-- Columns   : status
SELECT status FROM sys.v_$instance;
