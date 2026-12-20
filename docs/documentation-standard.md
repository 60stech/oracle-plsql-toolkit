# Documentation standard / Standard documentazione

- Header comment on every public unit (templates/doc-header.sql):
  purpose, @param, @return, @throws, @since with Oracle version.
- Package README: purpose, public API table, error codes, dependencies,
  deployment order, version history, spatial SRID/tolerance if relevant.
- Document why and constraints, not code paraphrase. Mark version-gated
  code with -- REQUIRES: <version>+.
- Generate HTML docs from comments (pldoc/Natural Docs style) in CI;
  docs must not claim behaviour tests do not prove.

- Header su ogni unità pubblica; README di package con API, codici errore,
  dipendenze, ordine deploy, storico; SRID/tolleranza se spaziale.
- Documentare perché e vincoli, non parafrasi del codice.
