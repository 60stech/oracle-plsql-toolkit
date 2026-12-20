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
- Database Administrator's Guide: `admin/` — instance, storage, users,
  scheduler, Resource Manager, monitoring (see offline synthesis
  `docs/database-administration-reference.md`).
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

## Maintainer-supplied PDF sources (link only, synthesis in repo)
- Historical baseline: PL/SQL User's Guide and Reference 10g Release 1
  (B10807-01): https://docs.oracle.com/cd/B13789_01/appdev.101/b10807.pdf
  Language baseline only; do not use for modern defaults/licensing.
- 19c PL/SQL Packages and Types Reference:
  https://docs.oracle.com/en/database/oracle/oracle-database/19/arpls/index.html
- 19c PL/SQL Language Reference:
  https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/index.html
- 21c Packages release changes:
  https://docs.oracle.com/en/database/oracle/oracle-database/21/arpls/release-changes.html
- Release 26 PL/SQL Packages and Types Reference:
  https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/
- Oracle Spatial historical 10g PDF supplied by maintainer:
  https://docs.oracle.com/cd/B12037_01/appdev.101/b10826.pdf
- Spatial 19c PDF:
  https://docs.oracle.com/cd/F19136_01/spatl/spatial-and-graph-developers-guide.pdf
- Spatial 19c/21c release changes:
  https://docs.oracle.com/en/database/oracle/oracle-database/19/spatl/changes-this-release-oracle-spatial-developers-guide.html
  https://docs.oracle.com/en/database/oracle/oracle-database/21/spatl/changes-this-release-oracle-spatial-developers-guide.html

## Database administration sources (link only, synthesis in repo)
- Historical baseline supplied by maintainer: Administrator's Guide
  12c Release 1 (12.1), E41484-15 (July 2017):
  https://docs.oracle.com/database/121/ADMIN/E41484-15.pdf
  Structure/baseline only; defaults, multitenant and auditing changed
  materially in later releases — do not run 12.1 procedures on
  19c/23ai/26ai without checking the release book.
- 19c Administrator's Guide:
  https://docs.oracle.com/en/database/oracle/oracle-database/19/admin/index.html
- 21c Administrator's Guide (multitenant-only architecture):
  https://docs.oracle.com/en/database/oracle/oracle-database/21/admin/index.html
- 23ai documentation portal (open Administrator's Guide from there):
  https://docs.oracle.com/en/database/oracle/oracle-database/23/
- 26ai Administrator's Guide (traditional auditing, EM Express, DRA
  and original `exp` desupported; verify per RU):
  https://docs.oracle.com/en/database/oracle/oracle-database/26/admin/index.html
- Offline synthesis: `docs/database-administration-reference.md` +
  `checklists/dba-operations.md` (operations, dictionary evidence,
  daily/weekly/change/incident checklists, licensing caveats).
  RMAN, Multitenant, Security, Tuning, Upgrade, Net Services, ASM,
  Data Guard and RAC have separate official books via the portal.

Offline rule: links do not work offline. The repo reference files carry
the original synthesis (signatures, caveats, version floors, examples);
official PDFs/books are for live verification at the exact release.
