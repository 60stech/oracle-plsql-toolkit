# Oracle MCP connection — read + gated DDL/DML (v0.8.0)

Optional live-database access for this toolkit. Preferred transport is
Oracle's official **SQLcl MCP Server** (`sql -mcp`, built into Oracle
SQLcl): you install SQLcl, save named connections locally, and register the
server in Claude Code at local/user scope. Since v0.6.0 (multi-database profiles v0.7.0) the plugin also
**bundles a Python MCP server as loose source** (`mcp/oracle_mcp_server.py`,
mock tests in `mcp/test_oracle_mcp_server.py`) as the approved fallback
when SQLcl is unavailable. It bundles no credentials, wallets or connection
strings either way. Skill rules in
`skills/oracle-plsql/SKILL.md` §13 (EN) / `skills/oracle-plsql-it/SKILL.md`
§13 (IT) and `checklists/mcp-ddl-dml.md` govern every call.

Official source: Oracle SQLcl documentation, "Starting and Managing the
SQLcl MCP Server" —
https://docs.oracle.com/en/database/oracle/sql-developer-command-line/26.2/sqcug/starting-managing-sqlcl-mcp-server.html
(verify the page for your installed SQLcl release; tool names and restrict
levels change between releases).

## Model: two connections, two privilege levels

Never give the agent one all-powerful login. Create two database users and
two saved SQLcl connections:

| Connection | DB user grants | Use |
|---|---|---|
| `oracle_ro` | `CREATE SESSION`, `SELECT` on approved schemas/views only | Schema mapping, dictionary, plans, Spatial validation, row counts |
| `oracle_rw` | Least privilege for the target schema only: DML on named tables, DDL on own schema objects; no `DBA`, no `SYSDBA`, no `ANY` privileges | Requested DDL/DML after the confirmation gate |

Production: read-only connection only, unless a written change process says
otherwise. Development/test is where `oracle_rw` belongs.

## Setup (credentials stay outside the repo)

1. Install Oracle SQLcl locally (Java runtime per Oracle requirements) and
   note the absolute path of `sql` / `sql.exe`.
2. Save named connections in SQLcl's local connection store. MCP clients can
   only use saved connections with a saved password, so the secret lives in
   SQLcl's store on your machine — never in this repo, `.mcp.json`, prompts
   or chat:

   ```sql
   conn -save oracle_ro -savepwd <user>/<password>@//<host>:1521/<service>
   conn -save oracle_rw -savepwd <user>/<password>@//<host>:1521/<service>
   ```

   Wallet/TCPS and `TNS_ADMIN` variants follow the Oracle SQLcl docs; keep
   wallet files outside any Git working tree.
3. Register the server in Claude Code at **local or user scope** (not
   project scope, so nothing connection-specific is committed):

   ```bash
   claude mcp add --transport stdio oracle-sqlcl -- /absolute/path/to/sqlcl/bin/sql -mcp
   ```

   Add `--env TNS_ADMIN=/path/to/network/admin` before `--` only if you use
   `tnsnames.ora`. SQLcl restrict levels (`-R`) limit SQLcl host/OS
   commands: check the level semantics for your SQLcl release in the
   official docs and pass the most restrictive level that still allows the
   SQL tools you need. Do not assume a safe default.
4. Verify in Claude Code with `/mcp`, then a read-only probe on
   `oracle_ro`: current user, container, version banner, one dictionary
   query. Confirm the agent sees the database you think it sees before any
   write is discussed.

`templates/mcp-oracle.example.json` shows the equivalent JSON shape with
placeholders only. It is an example, not an active `.mcp.json`: copy it to
your local Claude Code configuration, replace the SQLcl path, and never
fill it with passwords, hosts you must protect, or wallet paths you share.

## GitHub Copilot CLI registration (v0.8.0)

Same servers, different registration: skill copies in `.github/skills/`,
MCP config in `~/.copilot/mcp-config.json`, project `.mcp.json` or shared
`.github/mcp.json` (no credentials, `${VAR}` references). Templates:
`templates/copilot-mcp-config.example.json` (Python, read-only tools by
default) and `templates/copilot-mcp-sqlcl.example.json`. Full steps and
Windows helper: `docs/copilot-cli.md`. The gate below is unchanged.

## Fallback without SQLcl: bundled Python MCP server (v0.7.0)

If SQLcl is unavailable, use the bundled **local Python MCP server**
`mcp/oracle_mcp_server.py` (preferred over Node: mature `python-oracledb`
driver, thin mode often needs no Oracle Instant Client, cleaner
transaction/bind-variable/audit control). SQL*Plus is a last resort only:
no native MCP, fragile output parsing, safety and audit all hand-built.

Setup:

```bash
pip install -r mcp/requirements.txt   # oracledb; review/pin first
python3 mcp/test_oracle_mcp_server.py # mock tests, no DB/credentials
claude mcp add --transport stdio oracle-python \
  --env ORACLE_RO_USER=<ro_user> --env ORACLE_RO_PASSWORD=<from-keychain> \
  --env ORACLE_RO_DSN=//<host>:1521/<service> \
  -- python3 /absolute/path/to/oracle-plsql-toolkit/mcp/oracle_mcp_server.py
```

Add the `ORACLE_RW_*` trio only where writes are allowed, and
`ORACLE_MCP_AUDIT_LOG=/path/outside/repo/audit.jsonl` for the append-only
audit log. `templates/mcp-oracle-python.example.json` shows the JSON shape
(placeholders only). Prefer a keychain/wrapper so secrets stay out of shell
history. `ORACLE_MCP_MOCK=1` runs an in-memory fake for tests/demos only.

### Multiple databases: named profiles (v0.7.0)

One server, many databases. Save a profiles JSON **outside Git**
(`templates/mcp-oracle-profiles.example.json` is the shape) and point
`ORACLE_PROFILES_FILE` at it, or pass `ORACLE_PROFILES_JSON` inline.
Each profile names its environment and RO/RW endpoints by
**host (IP), port, service, user** and `password_env` — the name of the
environment variable holding the secret, never a literal password
(literal `password` keys are rejected). `dsn` may replace
host/port/service. Example endpoint:
`{"host":"192.168.1.10","port":1521,"service":"DEVDB","user":"ro_dev","password_env":"ORACLE_DEV_RO_PASSWORD"}`.

Rules enforced in code, not just prompts:

- Every tool takes optional `profile` (default: `default_profile`);
  `oracle_profiles` lists profiles without secrets. Verify with
  `oracle_identity {"profile":"prod"}` before trusting a target.
- `environment: prod/production` is **read-only by default** even if an
  `rw` endpoint exists; writes need explicit `"allow_writes": true`
  plus the normal gate. `"readonly": true` locks any profile.
- A pending DDL/DML change is bound to its profile: dry-run on that
  profile's RO, execute/commit/rollback on that profile's RW, and the
  confirmation repeats the profile:
  `EXECUTE <change_id> <hash> <profile>` (destructive: object name after
  the profile). Wrong-profile confirmation is rejected.
- Legacy `ORACLE_RO_*` / `ORACLE_RW_*` keeps working as profile
  `default`. Audit log records the profile, never passwords/bind values.
- SQLcl path equivalent: one saved connection pair per database
  (`dev_ro/dev_rw`, `prod_ro` only); name the connection in every request.


Tools (narrow, allowlisted server-side; multi-statement and comments
rejected): `oracle_profiles`, `oracle_identity`, `oracle_query_readonly` (SELECT/WITH, binds,
row cap), `oracle_explain_plan`, `oracle_compile_check`,
`oracle_spatial_validate`, and the gated write pair
`oracle_dml_request`/`oracle_ddl_request` → `oracle_dml_execute`/
`oracle_ddl_execute` → `oracle_commit`/`oracle_rollback`. A request
registers the change (DML: dry-run SELECT counted on RO; rollback plan
mandatory) and returns `change_id` + SQL hash; execution requires the
confirmation string `EXECUTE <change_id> <hash> <profile>` (destructive: object
name repeated after the profile), runs once on `oracle_rw`, and DML stays uncommitted until
`oracle_commit` with `COMMIT <change_id>`.

The fallback changes the transport, never the rules:

- Same two users/connections (`oracle_ro` SELECT-only, `oracle_rw` least
  privilege), same read default, same DDL/DML gate, dry-run, rollback,
  verification and audit log as below.
- Credentials from environment variables or OS keychain only — never in
  the repo, `.mcp.json`, prompts or chat. Wallet/`TNS_ADMIN` files stay
  outside any Git working tree.
- Expose narrow tools, not a generic SQL executor: read-only query with
  bind variables, row cap and timeout; explain plan; compile check;
  Spatial validation; and separate DDL/DML *request* tools that return
  the dry-run/rollback package and execute only after the confirmation
  gate. Reject multi-statement input and statement types outside each
  tool's allowlist server-side, not just in the prompt.
- DML stays uncommitted until verification, then explicit `COMMIT`;
  DDL implicit-commit warning still applies.
- Pin and review dependencies (`python-oracledb`, MCP SDK) like any
  executable code: this server runs with your database credentials.

The bundled server is mock-tested (13 tests: multi-profile routing, prod read-only, read allowlist, gate,
destructive confirmation, commit/rollback, audit without bind values) but
not live-tested against a real Oracle database yet; first use read-only
on a development instance, same as SQLcl.

## Read path (default)

- Always start on `oracle_ro`. Map schema, constraints, indexes, Spatial
  metadata, invalid objects and plans before proposing a change.
- Bound every query: explicit columns, `FETCH FIRST n ROWS ONLY` (12c+) or
  `ROWNUM` guard, no unbounded scans of production tables, mask personal
  data in output.
- Dictionary evidence over memory: `USER_OBJECTS`, `USER_ERRORS`,
  `USER_CONSTRAINTS`, `USER_SDO_GEOM_METADATA`, `DBMS_XPLAN` with actual
  rows where licensed/available.

## Write path: request DDL/DML, never silent DDL/DML

The user may ask for DDL/DML. The agent may prepare and, after explicit
confirmation, execute it on `oracle_rw`. Sequence is mandatory:

1. **Request** — restate target connection, container/PDB, schema, objects,
   exact SQL, expected row/object impact, and why.
2. **Dry-run** — for DML, run the equivalent `SELECT` with the same
   predicates and report the row count and a masked sample; for DDL, show
   the current definition (`DBMS_METADATA.GET_DDL`), dependencies and
   invalid-object risk. Oracle DDL commits implicitly: say so.
3. **Rollback prepared before execution** — inverse DDL script, or for DML
   a backup/undo strategy (CTAS snapshot of affected rows, flashback where
   available, or explicit "not reversible" warning). No rollback plan, no
   execution.
4. **Confirmation gate** — show the exact final SQL and wait for the user's
   explicit go-ahead for that SQL on that connection. A generic "go ahead"
   earlier in the session does not cover new SQL, a new schema, or
   production. Destructive statements (`DROP`, `TRUNCATE`, `DELETE`/
   `UPDATE` without a selective `WHERE`, `ALTER ... DROP`) need the object
   name repeated back by the user.
5. **Execute once, in a transaction where Oracle allows it** — DML stays
   uncommitted until verification queries pass; then ask before `COMMIT`
   unless the user pre-approved commit for this change. DDL: execute,
   then immediately check `USER_OBJECTS`/`USER_ERRORS` and recompile.
6. **Verify** — row counts before/after, constraint/index state, Spatial
   validation where relevant, utPLSQL suite for affected packages.
7. **Audit** — append to the change log (below) before reporting success.

Hard stops: no `SYS`/`SYSTEM` work through MCP, no direct dictionary DML,
no disabling constraints/triggers to "make it pass", no grants/role changes
without a separate explicit request, no data exfiltration to files or
external services, no credentials in SQL text, comments or logs.

## Audit log

Keep one append-only log per project, outside the database repo if it
contains environment names: timestamp, connection name (never password),
container/schema, request summary, dry-run result, exact SQL executed,
confirmation wording, rows/objects affected, verification result, rollback
script location. Database-side, enable unified auditing / `DBMS_FGA` on
sensitive tables where licensed and appropriate; the MCP user's actions
must be attributable to that user, never a shared application account.

## Failure and rollback

- DML error before commit: `ROLLBACK`, report the Oracle error verbatim,
  do not retry with silently widened predicates.
- DDL error mid-script: stop, list which statements already committed
  implicitly, run the prepared inverse script only after user confirmation.
- Wrong connection/container detected at any point: disconnect, say so
  plainly, re-verify identity before continuing.

## Limits

MCP access does not replace change management, backups, or testing on a
real instance. Tool names, restrict levels and saved-connection behaviour
depend on the SQLcl release: verify against the official Oracle page for
your version. This toolkit has not been live-tested against a real Oracle
database through MCP yet (Python server: mock tests only); first use must be read-only on a development
instance.


## Windows: `password_env` via Credential Manager (v0.7.1)

`scripts/Start-ClaudeOracle.ps1` needs no external PowerShell module (Windows does not ship `Get-StoredCredential`). Keep profiles JSON outside Git (default `~\.oracle-profiles.json`) with only `password_env` names. First run: `powershell -ExecutionPolicy Bypass -File .\scripts\Start-ClaudeOracle.ps1` prompts hidden for each password and stores Credential Manager targets `60sTech/<VARIABLE>`, then launches Claude Code with session-only variables and removes them on exit. Variants: `-Update`, `-NoLaunch` (dot-source), `-ProfilesFile <path>`. Full Italian guide: `docs/windows-password-env.md`. Script reviewed, not yet tested on the maintainer Windows PC; environment variables are visible to child processes of that session.
