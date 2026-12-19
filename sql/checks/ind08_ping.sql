-- Indicator : IND-08 Connection latency
-- Purpose   : the cheapest possible query, timed to get query_ms. Needs no READ grant.
-- Columns   : ok
SELECT 1 AS ok FROM dual;
