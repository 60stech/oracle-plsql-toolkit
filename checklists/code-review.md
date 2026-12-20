# Code review checklist / Checklist revisione
- [ ] Target Oracle version stated; no feature above it unflagged
- [ ] Header docs on public units: purpose, params, throws, since
- [ ] Anchored types (%TYPE/%ROWTYPE), explicit column lists, no SELECT *
- [ ] Exceptions logged with backtrace and re-raised; no WHEN OTHERS THEN NULL
- [ ] utPLSQL tests: happy path, boundaries, NULLs, exceptions
- [ ] Deployment + rollback scripts paired; compile check included
- [ ] Naming conventions followed (p_/l_/g_/c_/t_/e_)
