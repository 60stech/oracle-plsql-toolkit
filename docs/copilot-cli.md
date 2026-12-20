# GitHub Copilot CLI option (v0.8.0) / Opzione Copilot CLI

The toolkit works with **GitHub Copilot CLI** as well as Claude Code.
Reference Markdown, templates, checklists and the MCP servers (Oracle
SQLcl preferred, bundled Python fallback) are shared; only discovery and
registration differ. The Claude Code plugin manifest/agents do not load
in Copilot CLI — use the skill copies below instead.

## 1. Skill (project or personal)

Project skills are already in this repo:

```text
.github/skills/oracle-plsql/SKILL.md      (EN)
.github/skills/oracle-plsql-it/SKILL.md   (IT)
.github/muse-instructions.md           (thin pointer + safety rules)
```

Copilot CLI also discovers project skills in `.claude/skills/` and
`.agents/skills/`, and personal skills in `~/.copilot/skills/` or
`~/.agents/skills/`. For personal use copy a skill folder there; keep the
toolkit checkout available for `docs/`, `checklists/`, `templates/` and
`mcp/`, or copy those folders too. In Copilot CLI: `/skills reload`,
`/skills list`, then invoke `/oracle-plsql` (or `/oracle-plsql-it`), or
just ask an Oracle question and let Copilot match the description.
Inspect any skill before installing it: skills are instructions, and
`allowed-tools` omissions do not guarantee a permission prompt in
Copilot CLI.

## 2. MCP — Python fallback (read-only by default)

Edit `templates/copilot-mcp-config.example.json`: absolute path to
`mcp/oracle_mcp_server.py`, `ORACLE_PROFILES_FILE` outside Git, password
variables referenced as `${VAR}` (loaded from keychain/session, never
written in the file). Then either merge it into the user config
`~/.copilot/mcp-config.json`, save it as project `.mcp.json` (local) or
`.github/mcp.json` (shared, no credentials), or register from terminal:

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

Skill di progetto già in `.github/skills/` (EN/IT), personali in
`~/.copilot/skills/`; `/skills reload` e `/skills list` per verificare.
MCP: copia il template Python o SQLcl in `~/.copilot/mcp-config.json`,
`.mcp.json` locale o `.github/mcp.json` condiviso senza credenziali;
password solo da ambiente/keychain (`${VAR}`), profili fuori da Git.
Default sola lettura; DDL/DML solo con gate completo. Windows:
`scripts/Start-CopilotOracle.ps1`. Primo test sempre read-only su dev.

Official references: GitHub Docs, "Adding MCP servers for GitHub Copilot
CLI" and "Adding agent skills for GitHub Copilot CLI"
(docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/).
Copilot connectors/skills surfaces are evolving: verify paths and
commands against the current GitHub Docs for your Copilot CLI version.
