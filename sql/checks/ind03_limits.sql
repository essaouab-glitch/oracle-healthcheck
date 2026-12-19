-- Indicator : IND-03 Session and process utilization
-- Purpose   : the SESSIONS and PROCESSES limits (V$RESOURCE_LIMIT is empty in a PDB).
-- Grant     : READ on SYS.V_$PARAMETER
-- Columns   : name, value
SELECT name, value
  FROM sys.v_$parameter
 WHERE name IN ('sessions', 'processes');
