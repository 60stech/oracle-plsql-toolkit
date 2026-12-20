CREATE OR REPLACE PACKAGE employee_api AS
  /**
   * Employee maintenance API. / API manutenzione dipendenti.
   * Transaction: caller commits. / Transazione: commit al chiamante.
   * @since 1.0.0 (Oracle 11g+)
   */
  e_employee_not_found EXCEPTION;
  PRAGMA EXCEPTION_INIT(e_employee_not_found, -20001);

  PROCEDURE update_salary(
    p_employee_id IN employees.employee_id%TYPE,
    p_new_salary  IN employees.salary%TYPE
  );

  FUNCTION get_salary(
    p_employee_id IN employees.employee_id%TYPE
  ) RETURN employees.salary%TYPE;
END employee_api;
/
