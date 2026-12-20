# Expert / certified-level review protocol

For expert or Oracle-certified PL/SQL and Spatial developers. This toolkit
assumes you can read execution plans, data dictionary views and release
notes; it is a peer reviewer, not a tutorial and not an Oracle certification.

## Review order (stop at first blocker)
1. **Correctness & transactions** — atomicity, savepoints, autonomous
   transactions only for logging/audit, idempotency, concurrency (row locks,
   `SELECT ... FOR UPDATE NOWAIT/SKIP LOCKED`, optimistic locking with version
   columns), isolation assumptions stated.
2. **Architecture** — package API surface, dependency graph (`USER_DEPENDENCIES`),
   circular dependencies, edition-based redefinition impact, deployment order,
   rollback/forward-fix strategy, feature flags for risky releases.
3. **Security** — definer vs invoker rights, role-blindness of definer units,
   least privilege, VPD/RLS policies, redaction, unified auditing, second-order
   SQL injection, `DBMS_ASSERT` for identifiers, binds for values, no secrets.
4. **Performance with evidence** — actual plan (`DBMS_XPLAN.DISPLAY_CURSOR`
   with `ALLSTATS LAST`), cardinality estimates vs actuals, wait events,
   bind peeking / adaptive cursor sharing, histograms and extended statistics,
   partitioning and partition pruning, parallel execution side effects,
   PL/SQL context switches, bulk operations with `SAVE EXCEPTIONS`.
5. **Version & patch level** — feature floor, deprecations, optimizer changes
   (`OPTIMIZER_FEATURES_ENABLE` is a diagnostic, not a fix), SQL Plan
   Management baselines before upgrades.
6. **Spatial** — SRID/datum/tolerance, axis order, index health, validation
   quarantine, operator selectivity, licensing (Locator vs Spatial).
7. **Tests & observability** — utPLSQL branch coverage of business rules,
   negative/security tests, `DBMS_APPLICATION_INFO`, structured logging with
   correlation id, error code registry.

## Severity scale
- **Blocker**: data loss/corruption, injection, wrong SRID relabel, silent
  exception swallow, non-atomic money/stock movement.
- **Major**: plan regression risk, lock escalation, missing rollback,
  privilege excess, unvalidated geometry ingest.
- **Minor**: naming, doc gaps, non-anchored types, `DBMS_OUTPUT` leftovers.
Report file/line, evidence, concrete fix and version floor for every finding.
