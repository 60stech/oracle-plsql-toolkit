# Testing with utPLSQL / Test con utPLSQL

Install utPLSQL in a dedicated schema (see utplsql.org), grant execute to
the test schema only. Annotate test packages:

```sql
--%suite(Employee API)
--%test(Updates salary)
--%throws(-20001)
```

Run all: `EXEC ut.run();` — one suite: `EXEC ut.run('test_employee_api');`
CI: use SQLcl + utPLSQL CLI reporter (JUnit XML) and fail the build on red.

Rules: one behaviour per test; fixtures created in setup and removed in
teardown; never depend on production data; assert exceptions by error code;
compare cursors with ut.expect(cursor).to_equal(...); spatial asserts use
tolerance ranges, never exact float equality.

Regole: un comportamento per test; fixture create nel setup e rimosse nel
teardown; mai dipendere da dati di produzione; eccezioni assertite per
codice errore; confronti spaziali con tolleranze, mai uguaglianza float.
