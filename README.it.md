# Oracle PL/SQL Toolkit — 60s Tech

[English](README.md) · [Italiano](README.it.md)

Plugin Claude Code per **sviluppatori Oracle PL/SQL e Spatial esperti /
certificati**: revisione architettura, performance e sicurezza, sviluppo,
documentazione e test:
compatibilità versioni da **11g a 23ai**, regole di sicurezza e
performance, pattern di test utPLSQL, template deploy/rollback e modulo
**Oracle Spatial** (SDO_GEOMETRY, disciplina SRID, indici spaziali,
validazione).

## Installazione

```bash
claude plugin install oracle-plsql-toolkit --marketplace 60stech/oracle-plsql-toolkit
```

Fallback per versioni Claude Code precedenti:

```bash
claude plugin marketplace add 60stech/oracle-plsql-toolkit
claude plugin install oracle-plsql-toolkit@60stech
```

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
- **Checklist** — sicurezza, performance, code review, rilascio, spaziale.
- **Livello esperto** — `docs/expert-review.md` (protocollo di review
  principal blocker-first), `checklists/expert-certification.md`, riferimenti funzioni offline espansi (v0.3.0)
  `docs/plsql-function-reference.md` e
  `docs/spatial-function-reference.md` — sintesi nostra: firme, parametri,
  return, eccezioni, esempi originali, caveat e versioni minime 11g-23ai
  per PL/SQL/SQL/DBMS_* e Spatial SDO_* di uso comune, e `docs/oracle-official-references.md` con link alla documentazione
  ufficiale Oracle per release (11g-23ai). Presuppone conoscenza esperta;
  non è un tutorial né una certificazione Oracle.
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
3. Controlla hook/server MCP: questo plugin non ne ha.
4. Installa prima in un progetto di prova con backup Git di `.claude`.
5. Prova in sola lettura con l'agente scout prima di far modificare codice.

## Limiti

- La skill scrive per la versione dichiarata; non compila sul tuo database.
  Compila e lancia utPLSQL su istanza reale (o container Oracle Database
  Free 23ai) prima della produzione.
- La matrice versioni è una guida: fanno fede le release notes ufficiali
  Oracle del tuo patch level.
- Licenza Oracle Spatial dipende da edizione/versione (Locator vs Spatial
  completo): verifica prima dell'uso commerciale di feature avanzate.

## Licenza

MIT — vedi [LICENSE](LICENSE). Attribuzioni terze parti (utPLSQL Apache-2.0,
sample Oracle GitHub UPL-1.0, sottoinsieme EPSG/IOGP) in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); doc Oracle/OGC/ISO solo
linkate, non copiate. Creato da [60s Tech](https://60stech.it).
