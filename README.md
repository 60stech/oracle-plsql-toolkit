# Oracle PL/SQL Toolkit — 60s Tech

[English](README.md) · [Italiano](README.it.md)

A toolkit for **Claude Code and GitHub Copilot CLI** (choose your agent
under [Install](#install)) for **expert / Oracle-certified PL/SQL and Spatial
developers**: architecture, performance and security review, development,
documentation and testing: version-aware from **11g to 26ai**, with security and performance
rules, utPLSQL test patterns, deployment/rollback templates, an
**Oracle Spatial** module (SDO_GEOMETRY, SRID discipline, spatial indexes,
validation) and a **database administration (DBA)** reference
(instance/CDB-PDB, storage, users, scheduler, backup overview,
monitoring, patching; baseline Administrator's Guide 12.1 PDF supplied
by the maintainer, version notes 19c/21c/23ai/26ai) and optional
**live-database access via MCP** (v0.7.0): Oracle's SQLcl MCP Server
preferred, bundled Python MCP server (`mcp/oracle_mcp_server.py`,
mock-tested) as fallback. Read by default on a SELECT-only connection,
DDL/DML only on explicit request through dry-run, confirmation gate,
prepared rollback and audit log. Credentials stay outside Git (SQLcl saved
connections or environment/keychain); the plugin bundles no secrets —
see `docs/mcp-oracle.md`.

## Install

Same toolkit, two agents — pick your tab (GitHub READMEs have no real
tabs, so these are collapsible sections with anchor links):

| [Claude Code ↓](#install-claude-code) | [GitHub Copilot CLI ↓](#install-copilot-cli) |
| --- | --- |
| Plugin from the marketplace, skills + agents | Plugin from the marketplace, skills + agents (manual project/global install also supported) |

<a id="install-claude-code"></a>

<details open>
<summary><strong>Claude Code</strong> — install as a plugin</summary>

```bash
claude plugin install oracle-plsql-toolkit --marketplace 60stech/oracle-plsql-toolkit
```

Fallback for older Claude Code versions:

```bash
claude plugin marketplace add 60stech/oracle-plsql-toolkit
claude plugin install oracle-plsql-toolkit@60stech
```

You get the EN/IT skills (`oracle-plsql`, `oracle-plsql-it`) and the
scout/developer/reviewer agents. Optional live-database MCP access:
[docs/mcp-oracle.md](docs/mcp-oracle.md). Windows passwords from
Credential Manager: `scripts/Start-ClaudeOracle.ps1`
([docs/windows-password-env.md](docs/windows-password-env.md)).

</details>

<a id="install-copilot-cli"></a>

<details>
<summary><strong>GitHub Copilot CLI</strong> — install as a plugin from the marketplace</summary>

**Marketplace (recommended, global/user scope):** register this repo as
the `60stech` marketplace once, then install the plugin. Skills
(`oracle-plsql`, `oracle-plsql-it`) and the scout/developer/reviewer
agents are then available in every project, and updates are one command.

```bash
copilot plugin marketplace add 60stech/oracle-plsql-toolkit
copilot plugin install oracle-plsql-toolkit@60stech
```

Inside an interactive Copilot session the same commands work as
`/plugin marketplace add 60stech/oracle-plsql-toolkit` and
`/plugin install oracle-plsql-toolkit@60stech`. Manage it with
`copilot plugin list`, `copilot plugin update oracle-plsql-toolkit` and
`copilot plugin uninstall oracle-plsql-toolkit`. Then invoke
`/oracle-plsql` (EN) or `/oracle-plsql-it` (IT), or just ask an Oracle
question and let Copilot match the skill description.

**Manual alternative — project or global skills:** choose **project**
scope (skills only in this checkout) or **global/user** scope (skills
available in every project) without the plugin system.

**Project:** clone the repo and start Copilot inside it. The project
skills in `.github/skills/` (EN/IT) and
`.github/muse-instructions.md` are discovered automatically.

```bash
git clone https://github.com/60stech/oracle-plsql-toolkit
cd oracle-plsql-toolkit
copilot
```

Then, inside Copilot CLI:

```text
/skills reload
/skills list          <- you should see oracle-plsql and oracle-plsql-it
/oracle-plsql Oracle 19c. Review this PL/SQL package: security,
performance, 19c compatibility and missing utPLSQL tests. Do not edit files.
```

**Global/user:** keep the clone in a stable folder (the skill points to
its `docs/`, `checklists/`, `templates/` and `mcp/`), then copy both
skill folders to your personal Copilot skills directory. On macOS/Linux:

```bash
mkdir -p ~/.copilot/skills
cp -R .github/skills/oracle-plsql .github/skills/oracle-plsql-it ~/.copilot/skills/
```

On Windows PowerShell, from the clone:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.copilot\skills" | Out-Null
Copy-Item -Recurse -Force .github\skills\oracle-plsql, .github\skills\oracle-plsql-it "$env:USERPROFILE\.copilot\skills\"
```

Then start `copilot` in any project and run `/skills reload` and
`/skills list`. `~/.agents/skills/` is an alternative personal location;
use one location, not both, to avoid duplicate skills. To update: `git
pull` in the clone and repeat the copy. Global MCP registration goes in
`~/.copilot/mcp-config.json` (or `copilot mcp add ...`), with absolute
paths to this clone and credentials/profile files outside Git.

Optional live-database MCP access (read-only tools by default):
`templates/copilot-mcp-config.example.json` (bundled Python server) or
`templates/copilot-mcp-sqlcl.example.json` (Oracle SQLcl, preferred),
merged into `~/.copilot/mcp-config.json`, project `.mcp.json` or shared
`.github/mcp.json` (no credentials in shared files). Windows passwords
from Credential Manager: `scripts/Start-CopilotOracle.ps1`.
Full steps: [docs/copilot-cli.md](docs/copilot-cli.md).

Note: the marketplace plugin ships Copilot agents from `agents-copilot/`
(no model pin); the Haiku/Sonnet/Opus agents in `agents/` are the Claude
Code variants. Reference docs, templates, checklists, the MCP servers
and the DDL/DML gate are shared. MCP live-database access stays opt-in
(templates below), it is not auto-registered by the plugin install.

</details>

## What's inside

- **Skills** — `oracle-plsql` (EN) and `oracle-plsql-it` (IT): development
  rules, documentation headers, utPLSQL testing, performance, security,
  workflow and red flags. The skill always asks your target Oracle version
  first and marks newer features with `-- REQUIRES: <version>+`.
- **Agents** — `plsql-scout` (Haiku, read-only mapping), `plsql-developer`
  (Sonnet, implementation), `plsql-reviewer` (Opus, security/performance/
  compatibility review).
- **Docs** — `docs/version-compatibility.md` (11g/12c/18c/19c/21c/23ai
  feature matrix + deprecations), `docs/oracle-spatial.md`
  (SDO_GEOMETRY, SRID, spatial indexes, validation, operators),
  `docs/testing-utplsql.md`, `docs/documentation-standard.md`.
- **Templates** — package spec/body, utPLSQL test package, doc header,
  safe dynamic SQL (binds + `DBMS_ASSERT`), pagination per version,
  11g sequence-trigger fallback, spatial package, migration + rollback.
- **Checklists** — security, performance, code review, release, spatial,
  DBA operations (`checklists/dba-operations.md`).
- **DBA reference (v0.4.0)** — `docs/database-administration-reference.md`:
  original synthesis of database administration operations (safety gate,
  version map 12.1→26ai, instance/parameters, CDB/PDB, storage/redo/
  undo/temp, users/privileges/profiles, statistics, Scheduler/Resource
  Manager, RMAN/Data Pump overview, monitoring queries, distributed/MV,
  patching/upgrade, daily/weekly/change/incident checklists, licensing
  caveats). Official Administrator's Guide links per release in
  `docs/oracle-official-references.md`; RMAN/Multitenant/Security/
  Tuning/RAC/Data Guard keep their own official books.
- **Expert layer** — `docs/expert-review.md` (blocker-first principal review
  protocol), `checklists/expert-certification.md`, expanded offline function references (v0.3.0)
  `docs/plsql-function-reference.md` and `docs/spatial-function-reference.md`
  — our own synthesis: signatures, parameters, returns, exceptions,
  original examples, caveats and version floors 11g-23ai for common
  PL/SQL/SQL/DBMS_* and Spatial SDO_* work, plus
  `docs/oracle-official-references.md` with official Oracle documentation
  links per release (11g-23ai). Assumes expert knowledge; not a tutorial
  and not an Oracle certification.
- **MCP live database (v0.7.0)** — `docs/mcp-oracle.md` +
  `checklists/mcp-ddl-dml.md` + `templates/mcp-oracle.example.json` +
  `templates/mcp-oracle-python.example.json` (examples only, placeholders)
  + bundled Python server `mcp/oracle_mcp_server.py` with mock tests
  `mcp/test_oracle_mcp_server.py` and `mcp/requirements.txt`. Register
  Oracle SQLcl MCP (`sql -mcp`, preferred) or the Python fallback at
  local/user scope with multi-database profiles (`dev`/`test`/`prod`, host/port/service/user, passwords via env only; prod read-only by default), `oracle_ro` (SELECT only) and
  `oracle_rw` (least privilege). Reads are the default; requested DDL/DML
  runs only after dry-run, explicit confirmation of the exact SQL,
  prepared rollback, verification and audit logging.
- **Copilot CLI (v0.8.0; global install v0.8.2; marketplace plugin v0.9.0)** — `.github/plugin/marketplace.json` + root `plugin.json` (`copilot plugin marketplace add 60stech/oracle-plsql-toolkit`, then `copilot plugin install oracle-plsql-toolkit@60stech`), `agents-copilot/*.agent.md`, `docs/copilot-cli.md`, `.github/skills/oracle-plsql{,-it}/SKILL.md`, `.github/muse-instructions.md`, MCP config templates, `scripts/Start-CopilotOracle.ps1`. Same reference/MCP/gate as Claude Code.
- **Windows passwords (v0.7.1)** — `scripts/Start-ClaudeOracle.ps1` + `docs/windows-password-env.md`: Credential Manager without external modules; profiles JSON outside Git, session-only `password_env` variables, removed when Claude Code exits. Not yet tested on the maintainer PC.
- **Static checker** — `scripts/check_plsql.py` (Python 3 stdlib, read-only):
  flags swallowed exceptions, concatenated dynamic SQL, hard-coded
  credentials, `SELECT *`, `DBMS_JOB`, autonomous transactions and more.

```bash
python3 scripts/check_plsql.py path/to/package_body.sql
```

## Verify before you install (trust checklist)

A skill/plugin is instructions your agent will follow, and this repo ships
one executable script. Before installing anything — ours included:

1. Read `skills/*/SKILL.md` and `agents/*.md`: what tools each agent gets.
2. Read `scripts/check_plsql.py`: stdlib only, reads files you pass, no
   network, no writes, no subprocesses, no secrets.
3. Check for hooks/MCP servers: no hooks, and nothing auto-starts. The
   bundled Python MCP server (`mcp/oracle_mcp_server.py`) is executable
   code that would run with your DB credentials: read it and its tests
   before registering it. MCP access is opt-in either way
   (`docs/mcp-oracle.md`), credentials outside Git, SELECT-only reads.
4. Install first in a throwaway project with Git backup of `.claude`.
5. Test read-only: ask the scout agent to map a package before letting
   any agent edit code.

## Caveats

- Without MCP the skill writes code for the version you declare and
  cannot compile against your database. With MCP it can read and, after
  the gate, write — but MCP is not change management or a backup: always
  compile and run utPLSQL on a real instance (or a container: Oracle
  Database Free 23ai) before production, and first-test MCP read-only on
  a development instance. Python server mock-tested only; not yet
  live-tested through MCP by 60s Tech.
- Version matrix is a guide, not a substitute for official Oracle release
  notes at your patch level.
- Oracle Spatial licensing depends on edition/version: Locator vs full
  Spatial — verify before using advanced features commercially.

## License

MIT — see [LICENSE](LICENSE). Third-party attributions (utPLSQL Apache-2.0,
Oracle GitHub UPL-1.0 samples, EPSG/IOGP subset) in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); Oracle/OGC/ISO docs are
linked, not copied. Made by [60s Tech](https://60stech.it).
