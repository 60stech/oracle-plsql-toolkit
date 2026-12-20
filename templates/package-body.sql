CREATE OR REPLACE PACKAGE BODY employee_api AS

  PROCEDURE update_salary(
    p_employee_id IN employees.employee_id%TYPE,
    p_new_salary  IN employees.salary%TYPE
  ) IS
  BEGIN
    IF p_new_salary IS NULL OR p_new_salary < 0 THEN
      RAISE_APPLICATION_ERROR(-20002, 'Salary must be >= 0');
    END IF;

    UPDATE employees
       SET salary = p_new_salary
     WHERE employee_id = p_employee_id;

    IF SQL%ROWCOUNT = 0 THEN
      RAISE_APPLICATION_ERROR(-20001, 'Employee not found: ' || p_employee_id);
    END IF;
    -- No COMMIT: caller owns the transaction.
  END update_salary;

  FUNCTION get_salary(
    p_employee_id IN employees.employee_id%TYPE
  ) RETURN employees.salary%TYPE IS
    l_salary employees.salary%TYPE;
  BEGIN
    SELECT salary INTO l_salary
      FROM employees
     WHERE employee_id = p_employee_id;
    RETURN l_salary;
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(-20001, 'Employee not found: ' || p_employee_id);
  END get_salary;

END employee_api;
/
