# Official Oracle documentation by version

Links to Oracle's official documentation portals (no copied text). Always
open the release that matches your database patch level; behaviour, defaults
and licensing differ across versions.

## Documentation portals
- All releases: https://docs.oracle.com/en/database/oracle/oracle-database/
- 23ai: https://docs.oracle.com/en/database/oracle/oracle-database/23/
- 21c: https://docs.oracle.com/en/database/oracle/oracle-database/21/
- 19c: https://docs.oracle.com/en/database/oracle/oracle-database/19/
- 18c: https://docs.oracle.com/en/database/oracle/oracle-database/18/
- 12c: https://docs.oracle.com/en/database/oracle/oracle-database/12/
- 11g: https://docs.oracle.com/cd/E11882_01/index.htm

## Key books (append to the release portal above)
- PL/SQL Language Reference: `lnpls/` (23ai/21c/19c) — language, packages,
  collections, dynamic SQL, triggers.
- SQL Language Reference: `sqlrf/` — functions, analytic/aggregate, JSON.
- Database PL/SQL Packages and Types Reference: `arpls/` — DBMS_* signatures.
- Spatial Developer's Guide: `spatl/` — SDO_GEOMETRY, operators, indexing,
  coordinate systems, LRS/geocoding/raster licensing notes.
- Database Performance Tuning Guide: `tgdba/` — plans, statistics, AWR/ASH.
- Database Security Guide: `dbseg/` — privileges, VPD, auditing, redaction.
- Database Upgrade Guide: `upgrd/` — deprecations and behaviour changes.
- Error Messages: `ermes/` — ORA- codes at your release.

## Other official references
- utPLSQL documentation: https://www.utplsql.org/utPLSQL/
- Oracle Database Free (23ai) for local compile/test:
  https://www.oracle.com/database/free/
- Claude Code plugin/marketplace docs (Anthropic):
  https://docs.claude.com/en/docs/claude-code/plugins

Rule: cite the release-specific page in code reviews; a 23ai page does not
prove 11g/19c behaviour.
