CREATE OR REPLACE PACKAGE test_employee_api AS
  --%suite(Employee API)
  --%rollback(manual)

  --%beforeall
  PROCEDURE setup_data;

  --%afterall
  PROCEDURE teardown_data;

  --%test(Updates salary of existing employee)
  PROCEDURE updates_salary;

  --%test(Raises -20001 when employee is missing)
  --%throws(-20001)
  PROCEDURE raises_when_missing;

  --%test(Raises -20002 on negative salary)
  --%throws(-20002)
  PROCEDURE raises_on_negative_salary;
END test_employee_api;
/

CREATE OR REPLACE PACKAGE BODY test_employee_api AS
  c_test_id CONSTANT employees.employee_id%TYPE := -999001;

  PROCEDURE setup_data IS
  BEGIN
    INSERT INTO employees (employee_id, first_name, last_name, salary)
    VALUES (c_test_id, 'Test', 'User', 1000);
    COMMIT;
  END;

  PROCEDURE teardown_data IS
  BEGIN
    DELETE FROM employees WHERE employee_id = c_test_id;
    COMMIT;
  END;

  PROCEDURE updates_salary IS
  BEGIN
    employee_api.update_salary(c_test_id, 1500);
    ut.expect(employee_api.get_salary(c_test_id)).to_equal(1500);
    ROLLBACK;
  END;

  PROCEDURE raises_when_missing IS
  BEGIN
    employee_api.update_salary(-999999, 1000);
  END;

  PROCEDURE raises_on_negative_salary IS
  BEGIN
    employee_api.update_salary(c_test_id, -1);
  END;
END test_employee_api;
/
-- Run: EXEC ut.run('test_employee_api');
