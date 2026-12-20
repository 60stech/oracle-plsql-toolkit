# MCP DDL/DML gate checklist (v0.5.0)

Use with `docs/mcp-oracle.md`. Every box, in order, for every write.

## Before connecting

- [ ] SQLcl MCP server registered at local/user scope, not committed config
- [ ] Named profile chosen and verified (`oracle_profiles` + `oracle_identity`); prod read-only unless `allow_writes` explicit
- [ ] Two saved connections per database: `oracle_ro` (SELECT only) and `oracle_rw`
      (least privilege, own schema, no DBA/ANY/SYSDBA)
- [ ] Credentials only in SQLcl local store / wallet outside Git; nothing
      secret in repo, `.mcp.json`, prompts, SQL comments or logs
- [ ] Environment identified: dev/test vs production (production = RO
      unless written change process)
- [ ] SQLcl restrict level checked against official docs for installed
      release; no assumed safe default

## Read first

- [ ] Connected as `oracle_ro`; user/container/version verified by query
- [ ] Schema, constraints, indexes, Spatial metadata, invalid objects read
- [ ] Queries bounded (explicit columns, row limit), personal data masked
- [ ] Plan/dictionary evidence captured for performance claims

## Dry-run

- [ ] Exact SQL drafted; target schema/objects named
- [ ] DML: equivalent SELECT run, row count + masked sample reported
- [ ] DDL: current definition and dependencies captured; implicit-commit
      warning stated
- [ ] Impact estimate: rows/objects, locks, downtime, invalidations
- [ ] Rollback/inverse script prepared, or "not reversible" stated plainly

## Confirmation gate

- [ ] Exact final SQL + connection + container shown to the user
- [ ] Explicit go-ahead received for this SQL on this connection
- [ ] Destructive SQL: user repeated the object name back
- [ ] Commit policy agreed (ask before COMMIT vs pre-approved)

## Execute and verify

- [ ] Executed once on `oracle_rw`; no silent retries or widened predicates
- [ ] DML verified uncommitted (counts/sample), then COMMIT as agreed
- [ ] DDL followed by USER_OBJECTS/USER_ERRORS check and recompile
- [ ] Constraints/indexes/Spatial validation re-checked
- [ ] utPLSQL suite for affected packages run, failures verbatim

## Audit and close

- [ ] Audit log appended: when, connection, schema, dry-run, exact SQL,
      confirmation (includes profile name), impact, verification, rollback location
- [ ] Database auditing (unified audit / DBMS_FGA) confirmed where required
- [ ] Disconnected; summary states what changed and what remains unverified
