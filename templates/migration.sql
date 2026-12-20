-- Migration: <ticket> <description>   Target: Oracle 19c (min 12c)
-- Idempotent where possible; paired rollback in rollback.sql
SET DEFINE OFF
WHENEVER SQLERROR EXIT FAILURE ROLLBACK

-- DDL guard example (pre-23ai: no IF EXISTS)
DECLARE
  l_count NUMBER;
BEGIN
  SELECT COUNT(*) INTO l_count FROM user_tab_columns
   WHERE table_name = 'EMPLOYEES' AND column_name = 'COST_CENTER';
  IF l_count = 0 THEN
    EXECUTE IMMEDIATE 'ALTER TABLE employees ADD (cost_center VARCHAR2(20 CHAR))';
  END IF;
END;
/

@@employee_api_spec.sql
@@employee_api_body.sql

-- Compile check: fail loudly on invalid objects
DECLARE
  l_invalid NUMBER;
BEGIN
  SELECT COUNT(*) INTO l_invalid FROM user_objects WHERE status = 'INVALID';
  IF l_invalid > 0 THEN
    RAISE_APPLICATION_ERROR(-20999, l_invalid || ' invalid object(s) after deploy');
  END IF;
END;
/
