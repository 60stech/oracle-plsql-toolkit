# Security checklist / Checklist sicurezza
- [ ] Dynamic SQL: values bound with USING, identifiers via DBMS_ASSERT
- [ ] No string concatenation of user input into SQL
- [ ] Definer/invoker rights chosen deliberately and documented
- [ ] EXECUTE granted on packages, not DML on tables, to app users
- [ ] No credentials/wallet paths/connection strings in code or tests
- [ ] Error messages do not leak schema/data details to end users
- [ ] Sensitive tables: audit (unified auditing / FGA) enabled
- [ ] Network calls (UTL_HTTP/SMTP) behind ACLs, destinations allow-listed
