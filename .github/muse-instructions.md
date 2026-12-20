# Oracle PL/SQL Toolkit — Copilot instructions

For Oracle PL/SQL, Spatial or DBA work, use the `oracle-plsql` skill
(Italian: `oracle-plsql-it`) in `.github/skills/` and read the matching
reference in `docs/` before answering from memory. Always establish the
target Oracle version (11g-26ai) and profile/environment first.

Live database access is optional and read-only by default. Never ask for,
print or commit passwords: credentials come from environment/keychain
only (`docs/copilot-cli.md`, `docs/mcp-oracle.md`). DDL/DML only through
the gated request flow: dry-run, prepared rollback, explicit confirmation
of the exact SQL and profile, verification, audit. Copilot tool approval
is not a substitute for that gate. Production is read-only unless the
user explicitly enables writes for that profile and change.
