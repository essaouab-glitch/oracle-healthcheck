-- Indicator : IND-02 Tablespace usage
-- Purpose   : used percent of every tablespace (relative to its maximum size).
-- Grant     : READ on SYS.DBA_TABLESPACE_USAGE_METRICS
-- Columns   : tablespace_name, used_percent
SELECT tablespace_name, used_percent
  FROM sys.dba_tablespace_usage_metrics;
