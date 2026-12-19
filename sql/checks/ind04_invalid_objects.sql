-- Indicator : IND-04 Invalid objects
-- Purpose   : application objects in INVALID state. TOTAL is the full count; the rows
--             are a sample of 10, so the filter is written only once.
-- Grant     : READ on SYS.DBA_OBJECTS
-- Columns   : owner, object_name, object_type, total
SELECT owner, object_name, object_type, COUNT(*) OVER () AS total
  FROM sys.dba_objects
 WHERE status = 'INVALID'
   AND oracle_maintained = 'N'
 ORDER BY owner, object_name
 FETCH FIRST 10 ROWS ONLY;
