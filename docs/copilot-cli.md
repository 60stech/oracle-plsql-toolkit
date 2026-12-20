# GitHub Copilot CLI option (v0.8.2) / Opzione Copilot CLI

The toolkit works with **GitHub Copilot CLI** as well as Claude Code.
Reference Markdown, templates, checklists and the MCP servers (Oracle
SQLcl preferred, bundled Python fallback) are shared; only discovery and
registration differ. The Claude Code plugin manifest/agents do not load
in Copilot CLI — use the skill copies below instead.

## 1. Skill — project or global/user installation

### A. Project scope

Project skills are already in this repo:

```text
.github/skills/oracle-plsql/SKILL.md      (EN)
.github/skills/oracle-plsql-it/SKILL.md   (IT)
.github/muse-instructions.md           (thin pointer + safety rules)
```

Clone the repo, start `copilot` inside it, then run `/skills reload`
and `/skills list`. Copilot CLI also discovers project skills in
`.claude/skills/` and `.agents/skills/`.

### B. Global/user scope (every project)

Keep the clone in a stable folder: the copied skill still points to the
clone for `docs/`, `checklists/`, `templates/` and `mcp/`. Copy both
skill folders to the personal skills directory.

macOS/Linux, from the clone:

```bash
mkdir -p ~/.copilot/skills
cp -R .github/skills/oracle-plsql .github/skills/oracle-plsql-it ~/.copilot/skills/
```

Windows PowerShell, from the clone:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.copilot\skills" | Out-Null
Copy-Item -Recurse -Force .github\skills\oracle-plsql, .github\skills\oracle-plsql-it "$env:USERPROFILE\.copilot\skills\"
```

Then start `copilot` in any project: `/skills reload`, `/skills list`,
then invoke `/oracle-plsql` (or `/oracle-plsql-it`), or just ask an
Oracle question and let Copilot match the description. Personal skills
are also discovered in `~/.agents/skills/`; choose either
`~/.copilot/skills/` or `~/.agents/skills/`, not both, to avoid
duplicates. To update a global install: `git pull` in the stable clone
and repeat the copy (the global copies do not update themselves).

Inspect any skill before installing it: skills are instructions, and
`allowed-tools` omissions do not guarantee a permission prompt in
Copilot CLI.

## 2. MCP — Python fallback (read-only by default)

Edit `templates/copilot-mcp-config.example.json`: absolute path to
`mcp/oracle_mcp_server.py` in the stable clone, `ORACLE_PROFILES_FILE`
outside Git, password variables referenced as `${VAR}` (loaded from
keychain/session, never written in the file). For a **global/user MCP
install**, merge it into `~/.copilot/mcp-config.json` or register it
with `copilot mcp add` below; it is then available when Copilot starts
in any project. Use project `.mcp.json` (local) or `.github/mcp.json`
(shared, no credentials) only when the registration should belong to
one project:

```bash
copilot mcp add oracle-python --env ORACLE_PROFILES_FILE=/absolute/path/outside/repo/oracle-profiles.json -- python3 /absolute/path/to/oracle-plsql-toolkit/mcp/oracle_mcp_server.py
copilot mcp list
```

Note: `--env` values are stored in `~/.copilot/mcp-config.json`; pass only
non-secret values there. Password variables must already be in the
environment Copilot inherits (Windows: `scripts/Start-CopilotOracle.ps1`),
or reference them as `${VAR}` in the JSON `env` block. The example enables
only read tools (`oracle_profiles`, `oracle_identity`,
`oracle_query_readonly`, `oracle_explain_plan`, `oracle_compile_check`,
`oracle_spatial_validate`). To allow gated DDL/DML requests, add the
request/execute/commit/rollback tools listed in the template `_comment`;
the server-side gate (dry-run, rollback plan, exact confirmation with
profile, audit) still applies, and prod stays read-only unless
`allow_writes` is explicit in the profile.

## 3. MCP — Oracle SQLcl (preferred when available)

Use `templates/copilot-mcp-sqlcl.example.json` the same way, replacing
the SQLcl path. Saved SQLcl connections (`oracle_ro` SELECT-only,
`oracle_rw` least privilege, one pair per database) stay in SQLcl's
local store outside Git. Verify tool names/restrict levels against the
Oracle SQLcl docs for your release (`docs/mcp-oracle.md`).

## 4. Windows passwords

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Start-CopilotOracle.ps1
```

Same Credential Manager flow as Claude Code (`docs/windows-password-env.md`):
profiles JSON outside Git with `password_env` names only, session-only
variables removed when Copilot CLI exits. Reviewed, not yet tested on the
maintainer Windows PC.

## 5. First test (read-only)

```text
/oracle-plsql Use profile dev, read-only: list profiles, verify identity,
then map package <NAME> (version, dependencies, invalid objects). No DDL/DML.
```

## Italiano (sintesi)

**Progetto:** skill già in `.github/skills/` (EN/IT), avvia Copilot nel
clone. **Globale/utente:** tieni il clone in una cartella stabile e
copia `.github/skills/oracle-plsql` e `oracle-plsql-it` in
`~/.copilot/skills/` (Windows: `%USERPROFILE%\.copilot\skills\`);
comandi macOS/Linux e PowerShell nella sezione 1B sopra. In qualsiasi
progetto: `/skills reload` e `/skills list`. Aggiornamento globale:
`git pull` nel clone e ripeti la copia. MCP globale: template Python o
SQLcl unito in `~/.copilot/mcp-config.json` oppure `copilot mcp add`,
con percorsi assoluti al clone; `.mcp.json` locale o `.github/mcp.json`
condiviso solo per scope progetto, mai credenziali nei file condivisi.
Password solo da ambiente/keychain (`${VAR}`), profili fuori da Git.
Default sola lettura; DDL/DML solo con gate completo. Windows:
`scripts/Start-CopilotOracle.ps1`. Primo test sempre read-only su dev.

Official references: GitHub Docs, "Adding MCP servers for GitHub Copilot
CLI" and "Adding agent skills for GitHub Copilot CLI"
(docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/).
Copilot connectors/skills surfaces are evolving: verify paths and
commands against the current GitHub Docs for your Copilot CLI version.
