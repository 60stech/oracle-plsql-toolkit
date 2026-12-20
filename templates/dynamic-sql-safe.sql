-- Safe dynamic SQL: binds for values, DBMS_ASSERT for identifiers.
CREATE OR REPLACE PROCEDURE count_rows(
  p_table_name IN VARCHAR2,
  p_status     IN VARCHAR2,
  p_count      OUT NUMBER
) IS
  l_table VARCHAR2(261);
BEGIN
  l_table := DBMS_ASSERT.SQL_OBJECT_NAME(p_table_name);  -- raises if invalid
  EXECUTE IMMEDIATE
    'SELECT COUNT(*) FROM ' || l_table || ' WHERE status = :1'
    INTO p_count USING p_status;
END;
/
