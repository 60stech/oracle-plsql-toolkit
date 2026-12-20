-- Pagination by version / Paginazione per versione
-- 12c+ :
SELECT employee_id, last_name, salary
  FROM employees
 ORDER BY employee_id
OFFSET :p_offset ROWS FETCH NEXT :p_page_size ROWS ONLY;

-- 11g fallback:
SELECT * FROM (
  SELECT e.*, ROWNUM rn FROM (
    SELECT employee_id, last_name, salary FROM employees ORDER BY employee_id
  ) e WHERE ROWNUM <= :p_offset + :p_page_size
) WHERE rn > :p_offset;
