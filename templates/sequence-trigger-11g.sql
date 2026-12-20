-- 11g fallback for identity columns (12c+: use GENERATED ... AS IDENTITY)
CREATE SEQUENCE employees_seq START WITH 1 INCREMENT BY 1 CACHE 20;

CREATE OR REPLACE TRIGGER employees_bi
BEFORE INSERT ON employees
FOR EACH ROW
WHEN (new.employee_id IS NULL)
BEGIN
  :new.employee_id := employees_seq.NEXTVAL;
END;
/
