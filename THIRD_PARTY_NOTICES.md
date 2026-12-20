# Third-party notices

This file records what in this repository is ours, what is merely
referenced, and the attribution/conditions that apply to each third-party
source. It is a good-faith summary, not legal advice. When in doubt, the
licence text of the relevant project prevails over this summary.

## 1. This toolkit — MIT

The original code, templates, checklists and documentation summaries in
this repository are © 2026 60s Tech and licensed under the MIT License
(see `LICENSE`). Function/operator/package names, signatures in
abbreviated form, CRS codes and short factual descriptions are summarized
in our own words for interoperability and teaching; all examples are
original. No Oracle manual text, tables or examples are reproduced.

## 2. Oracle documentation — link only

Oracle Database and Oracle Spatial documentation is © Oracle and/or its
affiliates. This repository does **not** copy Oracle documentation text.
It links to the official documentation portals
(`docs/oracle-official-references.md`) and summarizes behaviour in
original wording. "Oracle", "Oracle Spatial" and related product names
are trademarks of Oracle; use here is nominative (identifying the
technology the toolkit targets) and implies no endorsement.

## 3. utPLSQL — Apache License 2.0 (referenced, not bundled)

Testing guidance in this toolkit references **utPLSQL**, the PL/SQL unit
testing framework, licensed under the Apache License, Version 2.0.

- Project: https://www.utplsql.org/utPLSQL/
- Licence: https://www.apache.org/licenses/LICENSE-2.0

utPLSQL is not vendored in this repository. If you install utPLSQL (or
vendor any part of it) alongside this toolkit, keep its copyright and
attribution notices, include a copy of the Apache License 2.0, and mark
any files you change, as that licence requires. Test templates here that
merely call utPLSQL APIs are our original code under §1; running them
requires your own utPLSQL installation under its licence.

## 4. Oracle sample code on GitHub — Universal Permissive License 1.0

Some Oracle-published sample repositories on GitHub are licensed under
the **Universal Permissive License, Version 1.0 (UPL-1.0)**.

- Licence text: https://oss.oracle.com/licenses/upl/

Policy for this toolkit: sample code is adapted or included **only** from
repositories whose licence has been verified in that repository (licence
file present and applicable to the files used). Where UPL-1.0 material is
included, the original copyright notice and the UPL-1.0 licence text (or
a link to it, with the notice retained in the file) are preserved as the
licence requires, and the file is marked as adapted. Repositories without
a verified licence are treated as all-rights-reserved: linked for
reference, never copied. No Oracle sample code is included unless a file
in this repository says so explicitly with its notice.

## 5. EPSG Geodetic Parameter Dataset — IOGP attribution

CRS codes, names and short factual attributes in
`docs/spatial-function-reference.md` (e.g. EPSG:4326, EPSG:32633,
EPSG:6707) come from the **EPSG Geodetic Parameter Dataset**, maintained
by the Geomatics Committee of the International Association of Oil &
Gas Producers (**IOGP**).

- Registry: https://epsg.org/

Attribution: EPSG data is © IOGP. This repository includes only a small
subset of codes/names for reference, with this attribution. Conditions
that apply to EPSG dataset use include: keep the attribution, do not
present modified data as the EPSG dataset, and do not distribute the
dataset itself (in whole or substantial part) for profit or as a
substitute for the registry. Anyone needing full CRS definitions,
operations or accuracy data should obtain them from the EPSG registry
under IOGP's terms of use. CRS definitions inside an Oracle database
(`MDSYS.SDO_COORD_REF_SYS`) are provided under your Oracle licence.

## 6. OGC and ISO standards — link only

References to OGC Simple Features / WKT / WKB / GeoJSON-related
specifications and to ISO standards (e.g. ISO 13249-3 SQL/MM Spatial)
are by name and link only. No OGC or ISO specification text is
reproduced; those documents remain © their respective organizations and
are obtained from them under their terms.

## 7. PostGIS — not included

PostGIS documentation is licensed CC BY-SA and PostGIS code under the
GPL. **No PostGIS documentation or code is included in this repository**,
precisely so that no share-alike or copyleft obligation attaches to this
MIT-licensed toolkit. Comparisons with PostGIS behaviour, where made,
are original summaries of facts, not adapted text. Do not paste PostGIS
documentation into this repository without relicensing review.

## 8. Other names

H3 is an open-source indexing system originally developed by Uber;
references here describe Oracle's 23ai SQL functions for it. Claude Code
is a product of Anthropic; plugin/marketplace references are nominative.
All other trademarks belong to their owners.

## 9. Adding third-party material — checklist

Before adding any external code, text, data or images to this repository:

1. Verify the licence in the source repository/package itself (not a
   blog summary) and record name, version, URL and licence here.
2. Confirm compatibility with MIT distribution of the whole; copyleft
   (GPL) and share-alike (CC BY-SA) material does not go in.
3. Preserve copyright/attribution notices and licence text as required;
   mark adapted files.
4. Prefer linking and original summary over copying, especially for
   vendor manuals and standards.
5. Datasets (EPSG, geocoder, boundary data) get their own entry with
   redistribution conditions before any data file is committed.
