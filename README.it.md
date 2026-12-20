# Oracle PL/SQL Toolkit — 60s Tech

[English](README.md) · [Italiano](README.it.md)

Toolkit per **Claude Code e GitHub Copilot CLI** (scegli l'agente in
[Installazione](#installazione)) per **sviluppatori Oracle PL/SQL e Spatial
esperti / certificati**: revisione architettura, performance e sicurezza, sviluppo,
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

Stesso toolkit, due agenti — scegli la tua tab (i README GitHub non
hanno tab vere: sono sezioni espandibili con link ancora):

| [Claude Code ↓](#installazione-claude-code) | [GitHub Copilot CLI ↓](#installazione-copilot-cli) |
| --- | --- |
| Plugin dal marketplace, skill + agenti | Plugin dal marketplace, skill + agenti (supportata anche installazione manuale progetto/globale) |

<a id="installazione-claude-code"></a>

<details open>
<summary><strong>Claude Code</strong> — installa come plugin</summary>

```bash
claude plugin install oracle-plsql-toolkit --marketplace 60stech/oracle-plsql-toolkit
```

Fallback per versioni Claude Code precedenti:

```bash
claude plugin marketplace add 60stech/oracle-plsql-toolkit
claude plugin install oracle-plsql-toolkit@60stech
```

Ottieni le skill EN/IT (`oracle-plsql`, `oracle-plsql-it`) e gli agenti
scout/developer/reviewer. Accesso opzionale al database live via MCP:
[docs/mcp-oracle.md](docs/mcp-oracle.md). Password Windows da
Credential Manager: `scripts/Start-ClaudeOracle.ps1`
([docs/windows-password-env.md](docs/windows-password-env.md)).

</details>

<a id="installazione-copilot-cli"></a>

<details>
<summary><strong>GitHub Copilot CLI</strong> — installa come plugin dal marketplace</summary>

**Marketplace (consigliato, scope globale/utente):** registra questo
repo come marketplace `60stech` una sola volta, poi installa il plugin.
Skill (`oracle-plsql`, `oracle-plsql-it`) e agenti
scout/developer/reviewer sono disponibili in ogni progetto, e gli
aggiornamenti sono un comando.

```bash
copilot plugin marketplace add 60stech/oracle-plsql-toolkit
copilot plugin install oracle-plsql-toolkit@60stech
```

In sessione interattiva Copilot valgono gli stessi comandi come
`/plugin marketplace add 60stech/oracle-plsql-toolkit` e
`/plugin install oracle-plsql-toolkit@60stech`. Gestione:
`copilot plugin list`, `copilot plugin update oracle-plsql-toolkit`,
`copilot plugin uninstall oracle-plsql-toolkit`. Poi invoca
`/oracle-plsql-it` (IT) o `/oracle-plsql` (EN), oppure fai una domanda
Oracle e lascia che Copilot agganci la skill dalla descrizione.

**Alternativa manuale — skill di progetto o globali:** scegli scope
**progetto** (skill solo in questo checkout) oppure **globale/utente**
(skill disponibili in ogni progetto) senza il sistema plugin.

**Progetto:** clona il repo e avvia Copilot al suo interno. Le skill di
progetto in `.github/skills/` (EN/IT) e
`.github/muse-instructions.md` vengono rilevate automaticamente.

```bash
git clone https://github.com/60stech/oracle-plsql-toolkit
cd oracle-plsql-toolkit
copilot
```

Poi, dentro Copilot CLI:

```text
/skills reload
/skills list          <- devi vedere oracle-plsql e oracle-plsql-it
/oracle-plsql-it Versione Oracle 19c. Rivedi questo package PL/SQL:
sicurezza, performance, compatibilità 19c e test utPLSQL mancanti.
Non modificare file.
```

**Globale/utente:** tieni il clone in una cartella stabile (la skill
rimanda ai suoi `docs/`, `checklists/`, `templates/` e `mcp/`), poi
copia entrambe le cartelle skill nella directory personale Copilot.
Su macOS/Linux:

```bash
mkdir -p ~/.copilot/skills
cp -R .github/skills/oracle-plsql .github/skills/oracle-plsql-it ~/.copilot/skills/
```

Su Windows PowerShell, dal clone:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.copilot\skills" | Out-Null
Copy-Item -Recurse -Force .github\skills\oracle-plsql, .github\skills\oracle-plsql-it "$env:USERPROFILE\.copilot\skills\"
```

Poi avvia `copilot` in qualsiasi progetto ed esegui `/skills reload` e
`/skills list`. `~/.agents/skills/` è una posizione personale
alternativa: usane una sola, non entrambe, per evitare skill duplicate.
Per aggiornare: `git pull` nel clone e ripeti la copia. La registrazione
MCP globale va in `~/.copilot/mcp-config.json` (oppure `copilot mcp add
...`), con percorsi assoluti a questo clone e credenziali/profili fuori
da Git.

Accesso opzionale al database live via MCP (tool sola lettura di
default): `templates/copilot-mcp-config.example.json` (server Python
incluso) o `templates/copilot-mcp-sqlcl.example.json` (Oracle SQLcl,
preferito), da unire in `~/.copilot/mcp-config.json`, `.mcp.json` di
progetto o `.github/mcp.json` condiviso (mai credenziali nei file
condivisi). Password Windows da Credential Manager:
`scripts/Start-CopilotOracle.ps1`.
Passi completi: [docs/copilot-cli.md](docs/copilot-cli.md).

Nota: il plugin da marketplace include agenti Copilot da
`agents-copilot/` (nessun modello fissato); gli agenti Haiku/Sonnet/Opus
in `agents/` sono le varianti Claude Code. Reference, template,
checklist, server MCP e gate DDL/DML sono condivisi. L'accesso MCP al
database live resta opt-in (template sotto), non viene registrato in
automatico dall'installazione del plugin.

</details>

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
- **Database live MCP (v0.7.0)** — `docs/mcp-oracle.md` +
  `checklists/mcp-ddl-dml.md` + `templates/mcp-oracle.example.json` +
  `templates/mcp-oracle-python.example.json` (solo esempi, placeholder) +
  server Python incluso `mcp/oracle_mcp_server.py` con test mock
  `mcp/test_oracle_mcp_server.py` e `mcp/requirements.txt`. Registra MCP
  SQLcl Oracle (`sql -mcp`, preferito) o il fallback Python a scope
  locale/utente con profili multi-database (`dev`/`test`/`prod`, host/porta/servizio/utente, password solo via env; prod sola lettura di default), `oracle_ro` (sola SELECT) e
  `oracle_rw` (minimo privilegio). Lettura di default; DDL/DML richiesto
  solo dopo dry-run, conferma esplicita del SQL esatto, rollback
  preparato, verifica e audit log.
- **Copilot CLI (v0.8.0; installazione globale v0.8.2; plugin marketplace v0.9.0)** — `.github/plugin/marketplace.json` + `plugin.json` root (`copilot plugin marketplace add 60stech/oracle-plsql-toolkit`, poi `copilot plugin install oracle-plsql-toolkit@60stech`), `agents-copilot/*.agent.md`, `docs/copilot-cli.md`, `.github/skills/oracle-plsql{,-it}/SKILL.md`, `.github/muse-instructions.md`, template config MCP, `scripts/Start-CopilotOracle.ps1`. Stessi reference/MCP/gate di Claude Code.
- **Password Windows (v0.7.1)** — `scripts/Start-ClaudeOracle.ps1` + `docs/windows-password-env.md`: Credential Manager senza moduli esterni; JSON profili fuori da Git, variabili `password_env` solo di sessione, rimosse alla chiusura di Claude Code. Non ancora provato sul PC del maintainer.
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
