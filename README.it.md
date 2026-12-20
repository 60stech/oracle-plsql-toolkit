# Oracle PL/SQL Toolkit — 60s Tech

[English](README.md) · [Italiano](README.it.md)

Plugin Claude Code per **sviluppatori Oracle PL/SQL e Spatial esperti /
certificati**: revisione architettura, performance e sicurezza, sviluppo,
documentazione e test:
compatibilità versioni da **11g a 26ai**, regole di sicurezza e
performance, pattern di test utPLSQL, template deploy/rollback, modulo
**Oracle Spatial** (SDO_GEOMETRY, disciplina SRID, indici spaziali,
validazione) e reference di **amministrazione database (DBA)**
(istanza/CDB-PDB, storage, utenti, scheduler, panoramica backup,
monitoraggio, patching; baseline PDF Administrator's Guide 12.1
fornito, note versioni 19c/21c/23ai/26ai) e accesso opzionale al
**database live via MCP** (v0.7.0): server ufficiale SQLcl Oracle
preferito, server MCP Python incluso (`mcp/oracle_mcp_server.py`, test
mock) come fallback. Lettura di default su connessione sola SELECT,
DDL/DML solo su richiesta esplicita con dry-run, gate di conferma,
rollback preparato e audit log. Credenziali fuori da Git (connessioni
salvate SQLcl o ambiente/keychain); il plugin non contiene segreti —
vedi `docs/mcp-oracle.md`.

## Installazione

```bash
claude plugin install oracle-plsql-toolkit --marketplace 60stech/oracle-plsql-toolkit
```

Fallback per versioni Claude Code precedenti:

```bash
claude plugin marketplace add 60stech/oracle-plsql-toolkit
claude plugin install oracle-plsql-toolkit@60stech
```

GitHub Copilot CLI: skill di progetto in `.github/skills/` (EN/IT) più
`.github/muse-instructions.md`; template MCP
`templates/copilot-mcp-config.example.json` (Python, tool sola lettura di
default) e `templates/copilot-mcp-sqlcl.example.json` (SQLcl).
Passi completi: `docs/copilot-cli.md`. Windows:
`scripts/Start-CopilotOracle.ps1`.

## Contenuto

- **Skill** — `oracle-plsql` (EN) e `oracle-plsql-it` (IT): regole di
  sviluppo, header di documentazione, test utPLSQL, performance, sicurezza,
  workflow e campanelli d'allarme. La skill chiede sempre prima la versione
  Oracle target e marca le feature più nuove con `-- REQUIRES: <versione>+`.
- **Agenti** — `plsql-scout` (Haiku, mappatura sola lettura),
  `plsql-developer` (Sonnet, implementazione), `plsql-reviewer` (Opus,
  revisione sicurezza/performance/compatibilità).
- **Documentazione** — `docs/version-compatibility.md` (matrice feature
  11g/12c/18c/19c/21c/23ai + deprecazioni), `docs/oracle-spatial.md`
  (SDO_GEOMETRY, SRID, indici spaziali, validazione, operatori),
  `docs/testing-utplsql.md`, `docs/documentation-standard.md`.
- **Template** — spec/body package, package test utPLSQL, header doc,
  SQL dinamico sicuro (bind + `DBMS_ASSERT`), paginazione per versione,
  fallback sequence-trigger 11g, package spaziale, migrazione + rollback.
- **Checklist** — sicurezza, performance, code review, rilascio, spaziale,
  operazioni DBA (`checklists/dba-operations.md`).
- **Reference DBA (v0.4.0)** — `docs/database-administration-reference.md`:
  sintesi originale delle operazioni di amministrazione (gate di
  sicurezza, mappa versioni 12.1→26ai, istanza/parametri, CDB/PDB,
  storage/redo/undo/temp, utenti/privilegi/profili, statistiche,
  Scheduler/Resource Manager, panoramica RMAN/Data Pump, query di
  monitoraggio, distribuito/MV, patching/upgrade, checklist
  giornaliere/settimanali/cambio/incidente, caveat licenze). Link
  ufficiali Administrator's Guide per release in
  `docs/oracle-official-references.md`; RMAN/Multitenant/Security/
  Tuning/RAC/Data Guard restano nei loro libri ufficiali.
- **Livello esperto** — `docs/expert-review.md` (protocollo di review
  principal blocker-first), `checklists/expert-certification.md`, riferimenti funzioni offline espansi (v0.3.0)
  `docs/plsql-function-reference.md` e
  `docs/spatial-function-reference.md` — sintesi nostra: firme, parametri,
  return, eccezioni, esempi originali, caveat e versioni minime 11g-23ai
  per PL/SQL/SQL/DBMS_* e Spatial SDO_* di uso comune, e `docs/oracle-official-references.md` con link alla documentazione
  ufficiale Oracle per release (11g-23ai). Presuppone conoscenza esperta;
  non è un tutorial né una certificazione Oracle.
- **Database live MCP
- **Copilot CLI (v0.8.0)** — `docs/copilot-cli.md`, `.github/skills/oracle-plsql{,-it}/SKILL.md`, `.github/muse-instructions.md`, template config MCP, `scripts/Start-CopilotOracle.ps1`. Stessi reference/MCP/gate; manifest plugin Claude e agenti non si caricano in Copilot CLI.
- **Password Windows (v0.7.1)** — `scripts/Start-ClaudeOracle.ps1` + `docs/windows-password-env.md`: Credential Manager senza moduli esterni; JSON profili fuori da Git, variabili `password_env` solo di sessione, rimosse alla chiusura di Claude Code. Non ancora provato sul PC del maintainer.
 (v0.7.0)** — `docs/mcp-oracle.md` +
  `checklists/mcp-ddl-dml.md` + `templates/mcp-oracle.example.json` +
  `templates/mcp-oracle-python.example.json` (solo esempi, placeholder) +
  server Python incluso `mcp/oracle_mcp_server.py` con test mock
  `mcp/test_oracle_mcp_server.py` e `mcp/requirements.txt`. Registra MCP
  SQLcl Oracle (`sql -mcp`, preferito) o il fallback Python a scope
  locale/utente con profili multi-database (`dev`/`test`/`prod`, host/porta/servizio/utente, password solo via env; prod sola lettura di default), `oracle_ro` (sola SELECT) e
  `oracle_rw` (minimo privilegio). Lettura di default; DDL/DML richiesto
  solo dopo dry-run, conferma esplicita del SQL esatto, rollback
  preparato, verifica e audit log.
- **Controllo statico** — `scripts/check_plsql.py` (Python 3 stdlib, sola
  lettura): segnala eccezioni ingoiate, SQL dinamico concatenato,
  credenziali hardcoded, `SELECT *`, `DBMS_JOB`, transazioni autonome.

```bash
python3 scripts/check_plsql.py percorso/package_body.sql
```

## Verifica prima di installare

Una skill/plugin è un'istruzione che l'agente seguirà, e questo repo
contiene uno script eseguibile. Prima di installare qualsiasi cosa:

1. Leggi `skills/*/SKILL.md` e `agents/*.md`: quali strumenti ha ogni agente.
2. Leggi `scripts/check_plsql.py`: solo stdlib, legge i file passati,
   niente rete, scritture, sottoprocessi o segreti.
3. Controlla hook/server MCP: niente hook, nulla si avvia da solo. Il
   server MCP Python incluso (`mcp/oracle_mcp_server.py`) è codice
   eseguibile con le tue credenziali DB: leggilo, con i test, prima di
   registrarlo. L'accesso MCP è opt-in (`docs/mcp-oracle.md`),
   credenziali fuori da Git, letture sola SELECT.
4. Installa prima in un progetto di prova con backup Git di `.claude`.
5. Prova in sola lettura con l'agente scout prima di far modificare codice.

## Limiti

- Senza MCP la skill scrive per la versione dichiarata e non compila sul
  tuo database. Con MCP può leggere e, dopo il gate, scrivere — ma MCP
  non è change management né backup: compila e lancia utPLSQL su istanza
  reale (o container Oracle Database Free 23ai) prima della produzione e
  prova MCP prima in sola lettura su istanza di sviluppo. Server Python
  solo test mock; non ancora testato live via MCP da 60s Tech.
- La matrice versioni è una guida: fanno fede le release notes ufficiali
  Oracle del tuo patch level.
- Licenza Oracle Spatial dipende da edizione/versione (Locator vs Spatial
  completo): verifica prima dell'uso commerciale di feature avanzate.

## Licenza

MIT — vedi [LICENSE](LICENSE). Attribuzioni terze parti (utPLSQL Apache-2.0,
sample Oracle GitHub UPL-1.0, sottoinsieme EPSG/IOGP) in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); doc Oracle/OGC/ISO solo
linkate, non copiate. Creato da [60s Tech](https://60stech.it).
