-- Indicator : IND-01 Database availability
-- Purpose   : open mode and restricted flag of the PDB the tool is connected to.
-- Grant     : READ on SYS.V_$PDBS
-- Columns   : open_mode, restricted
SELECT open_mode, restricted
  FROM sys.v_$pdbs
 WHERE con_id = TO_NUMBER(SYS_CONTEXT('USERENV', 'CON_ID'));
