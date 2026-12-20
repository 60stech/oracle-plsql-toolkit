# Oracle version compatibility — 11g → 23ai / Compatibilità versioni

Rule: write for the **lowest** version you must support. Mark anything newer
with `-- REQUIRES: <version>+`. Always confirm against the official Oracle
release notes for your exact patch level (e.g. 12.1 vs 12.2, 19c RU, 23.x).

Regola: scrivi per la versione **più bassa** da supportare. Marca il resto
con `-- REQUIRES: <versione>+` e verifica sulle release notes ufficiali del
tuo patch level esatto.

## Support status (indicative)

| Version | Type | Notes |
|---|---|---|
| 11g (11.2) | Legacy, out of support | Common in old estates; no security patches. Plan upgrade. |
| 12c (12.1/12.2) | Legacy | 12.2 was the bridge to 18c/19c naming. |
| 18c | Innovation release | Short support window; move to 19c. |
| 19c | Long Term Support | The safe enterprise baseline for years. |
| 21c | Innovation release | Short window; features later hardened in 23ai. |
| 23ai (23.x) | Long Term Support | Current baseline for new work. |

## Feature matrix (minimum version)

| Feature | Min version | Fallback on older versions |
|---|---|---|
| `LISTAGG` | 11.2 | `XMLAGG` / custom aggregate |
| `PIVOT` / `UNPIVOT` | 11.1 | `SUM(CASE WHEN ...)` |
| Compound triggers | 11.1 | Package state + statement/row triggers |
| `CONTINUE` in loops | 11.1 | `GOTO` label or restructure |
| Edition-based redefinition | 11.2 | Maintenance window deploys |
| `RESULT_CACHE` | 11.1 | Manual cache table / package state (careful RAC) |
| Identity columns | 12.1 | Sequence + trigger (template included) |
| `FETCH FIRST n ROWS ONLY` | 12.1 | `ROWNUM` wrapper query |
| Extended `VARCHAR2(32767)` in SQL | 12.1 (`MAX_STRING_SIZE=EXTENDED`) | `CLOB` |
| Invisible columns | 12.1 | Views to hide columns |
| `WITH FUNCTION` (PL/SQL in SQL) | 12.1 | Stored function (context-switch cost) |
| `PRAGMA UDF` | 12.1 | Inline logic / SQL expression |
| `UTL_CALL_STACK` | 12.1 | `DBMS_UTILITY.FORMAT_CALL_STACK` parsing |
| Implicit statement results (`DBMS_SQL.RETURN_RESULT`) | 12.1 | Explicit `REF CURSOR` OUT parameters |
| JSON in SQL (`JSON_VALUE`, `IS JSON`) | 12.1 basic, 12.2 fuller | `CLOB` + manual parsing (avoid) |
| `MATCH_RECOGNIZE` (pattern matching) | 12.1 | Analytic functions + self-joins |
| `APPROX_COUNT_DISTINCT` | 12.1 | Exact `COUNT(DISTINCT)` |
| PL/SQL white lists (`ACCESSIBLE BY`) | 12.2 | Naming discipline + grants |
| `LISTAGG ... ON OVERFLOW` | 12.2 | Truncate manually / `XMLAGG` |
| Polymorphic table functions | 18c | Pipelined functions with fixed shape |
| Private temporary tables | 18c | Global temporary tables |
| `LISTAGG(DISTINCT ...)` | 19c | Subquery de-duplication first |
| Table SQL macros | 19c | Views / pipelined functions |
| Automatic indexing | 19c (Exadata/ADB first) | Manual index review |
| Native `JSON` binary type | 21c | `CLOB`/`BLOB` with `IS JSON` check |
| Blockchain / immutable tables | 21c | Audit tables + grants + hashing |
| Scalar SQL macros | 21c | Stored functions |
| SQL `BOOLEAN` datatype | 23ai | `NUMBER(1)`/`VARCHAR2(1)` with check constraint |
| `IF [NOT] EXISTS` in DDL | 23ai | PL/SQL guard blocks checking dictionary |
| `SELECT` without `FROM` | 23ai | `FROM DUAL` |
| Qualified star `t.* EXCEPT/REPLACE` | 23ai | Explicit column lists |
| Annotations on objects | 23ai | Comments (`COMMENT ON`) |
| JSON Relational Duality views | 23ai | JSON generation functions / ORDS |
| `UPDATE ... FROM` style joins | 23ai (check patch) | `MERGE` / correlated update |
| `RETURNING OLD/NEW` values | 23ai | Separate queries / triggers |
| Schema-level privileges | 23ai | Per-object grants |

## Deprecations and removals to watch

- **`DBMS_JOB`** — deprecated for years in favour of `DBMS_SCHEDULER`;
  do not write new jobs with it on any version; migration required before
  upgrades beyond 19c/21c (verify desupport in your target release notes).
- **`LONG` / `LONG RAW`** — deprecated since 8i; migrate to `CLOB`/`BLOB`.
- **Oracle Multimedia (`ORD*` types)** — removed in newer releases; do not
  build new code on it.
- **`UTL_SMTP`/`UTL_TCP`/`UTL_HTTP` without ACLs** — network ACLs required
  since 11g; prefer APEX_MAIL/ORDS or an external mail service on 23ai.
- **`DBMS_LOB` temporary LOB leaks** — free temporaries explicitly;
  `DBMS_LOB.FREETEMPORARY` discipline matters on all versions.
- **NLS-dependent implicit conversions** — not deprecated, still dangerous:
  always `TO_DATE(x,'YYYY-MM-DD')`, `TO_CHAR` with format models.
- **`ROWNUM` pagination** — works everywhere, but on 12c+ prefer
  `FETCH FIRST ... OFFSET` for clarity; keep `ROWNUM` only for 11g targets.
- **Sequences via trigger** — on 12c+ identity columns are simpler, but
  trigger-based keys still work; do not mix both on one table.
- **Character set**: `AL32UTF8` is the assumption for new systems; on legacy
  `WE8ISO8859P1` databases, `VARCHAR2` byte vs char semantics bite — declare
  `VARCHAR2(n CHAR)` explicitly where it matters.

## Upgrade checklist (any jump)

1. Run `utPLSQL` suite on source and target; diff results.
2. Recompile all invalid objects; check `USER_ERRORS` and editioning views.
3. Search code for deprecated APIs above (`grep -ri dbms_job` etc.).
4. Check `COMPATIBLE` parameter and `MAX_STRING_SIZE` before using new types.
5. Re-gather statistics; compare execution plans for top SQL (`V$SQL`).
6. Test dynamic SQL, scheduler jobs, ACLs, wallets and external procedures —
   the things that break silently.
