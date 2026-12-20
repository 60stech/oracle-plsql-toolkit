# Oracle Spatial — expert function & operator reference

Original summaries written for this toolkit. Signatures are abbreviated to
the common overloads; parameter names/defaults and availability vary by
release and patch level. Confirm against the Spatial Developer's Guide for
**your** release before production use (`docs/oracle-official-references.md`).
No manual text is reproduced here; see `THIRD_PARTY_NOTICES.md`.

Conventions used below:

- `geom` = `SDO_GEOMETRY`, `tol` = tolerance `NUMBER`, `diminfo` =
  `SDO_DIM_ARRAY` (usually read from `USER_SDO_GEOM_METADATA.DIMINFO`).
- `-- REQUIRES: 19c+` style markers mean: do not ship that call to a lower
  target without a fallback. Unmarked = available since at least 11g in
  substance, but still verify overloads (e.g. `unit` arguments) per release.
- Operators (`SDO_*` in `WHERE`) are index-driven; `SDO_GEOM.*` functions are
  exact geometry computations that normally scan. Choosing the wrong one is
  the most common Spatial performance bug.

## 1. Data model: SDO_GEOMETRY, GTYPE, constructors

`SDO_GEOMETRY` attributes, in constructor order:

```sql
SDO_GEOMETRY(sdo_gtype, sdo_srid, sdo_point, sdo_elem_info, sdo_ordinates)
--           NUMBER     NUMBER    SDO_POINT_TYPE  SDO_ELEM_INFO_ARRAY  SDO_ORDINATE_ARRAY
SDO_POINT_TYPE(x, y, z)          -- z NULL for 2D points
SDO_ELEM_INFO_ARRAY(...)         -- VARRAY of NUMBER, triplets (see below)
SDO_ORDINATE_ARRAY(...)          -- VARRAY of NUMBER, flat ordinates
```

Rules that bite in review:

- Point geometries: use `SDO_POINT`, leave elem_info/ordinates `NULL`
  (optimized storage). Lines/polygons: `SDO_POINT` is `NULL`, geometry lives
  in elem_info + ordinates. Never populate both.
- Axis order in storage is always **x then y**: for SRID 4326 that is
  **longitude, latitude**, whatever the EPSG registry axis order for the CRS
  says (EPSG:4326 is formally lat/lon; Oracle stores lon/lat). Swapped
  coordinates around Italy often still "validate" — range-check at ingest
  (lon ≈ 6–19, lat ≈ 35–47 for Italian data) instead of trusting validity.
- `SDO_SRID` must match the metadata row SRID for the column and must exist
  in `MDSYS.SDO_COORD_REF_SYS`. `NULL` SRID = local/unknown CRS: no
  reprojection, no geodetic math, tolerance in raw coordinate units. Never
  "fix" a wrong SRID by updating the number — that relabels, it does not
  transform (see §7).
- Empty vs NULL: a `NULL` geometry, a geometry with all attributes `NULL`,
  and a zero-area polygon are three different states. Decide per column;
  operators skip NULLs, aggregates ignore them, validation reports them
  differently.

### GTYPE encoding (`DLTT`)

| Digit | Meaning |
|---|---|
| `D` | dimensionality: 2, 3 or 4 stored ordinates per vertex |
| `L` | LRS measure dimension position: 0 = none, 3 or 4 = measure is 3rd/4th ordinate |
| `TT` | type: 00 unknown, 01 point, 02 line/curve, 03 polygon, 04 collection, 05 multipoint, 06 multiline/multicurve, 07 multipolygon |

Common values: `2001` point, `2002` line, `2003` polygon, `2004` collection,
`2005` multipoint, `2006` multiline, `2007` multipolygon, `3001/3002/3003`
3D equivalents, `3302` LRS line with measure as 3rd ordinate (x,y,m),
`4402` x,y,z,m. A 3D GTYPE with 2D ordinate counts (or vice versa) is a
classic corrupt-load symptom: validation catches it, the index may not.

### ELEM_INFO triplets

Each element is `(starting_offset, etype, interpretation)`; offset is
1-based into the ordinate array.

| etype | Element | interpretation |
|---|---|---|
| 1 | point / point cluster | number of points in cluster (1 = single) |
| 2 | linestring | 1 = straight segments, 2 = circular arcs |
| 1003 | exterior polygon ring | 1 = straight, 2 = arcs, 3 = optimized rectangle (2 corners), 4 = circle (3 points) |
| 2003 | interior ring (hole) | as 1003 |
| 1005 / 2005 | compound exterior / interior ring | number of sub-elements that follow |
| 4 | collection member header (in some composite forms) | varies — verify per release |

Expert caveats:

- Rings must close (first = last vertex) except optimized rectangle/circle
  forms; exterior/interior orientation should follow the right-hand rule
  convention your toolchain expects — Oracle is tolerant, downstream GIS
  often is not. Normalize orientation at ingest if you export.
- Arcs/circles are not supported in geodetic CRSs or across transformations:
  densify first with `SDO_GEOM.SDO_ARC_DENSIFY(geom, diminfo|tol [, arc_tol])`.
- Optimized rectangles (`1003,3`) are efficient but surprise tools that
  assume explicit rings; expand before WKT/GeoJSON export if consumers
  misbehave.
- Methods on the type (check release): `geom.GET_GTYPE()`,
  `geom.GET_DIMS()`, `geom.GET_LRS_DIM()`, `geom.ST_COORDDIM()`,
  `geom.ST_DIMENSION()`, `geom.ST_ISEMPTY()`. Prefer `SDO_GTYPE` attribute
  access in SQL predicates you want the optimizer to reason about.

### Constructor examples (original)

```sql
-- Rome, WGS84 lon/lat
SDO_GEOMETRY(2001, 4326, SDO_POINT_TYPE(12.4964, 41.9028, NULL), NULL, NULL)

-- Simple projected polygon (metres, UTM 33N): closed ring, x y pairs
SDO_GEOMETRY(2003, 32633, NULL,
  SDO_ELEM_INFO_ARRAY(1, 1003, 1),
  SDO_ORDINATE_ARRAY(291000,4641000, 292000,4641000,
                     292000,4642000, 291000,4642000, 291000,4641000))

-- From text (SRID assigned by caller; WKT itself carries none here)
SDO_UTIL.FROM_WKTGEOMETRY('POINT (12.4964 41.9028)')  -- then set SRID deliberately
```

## 2. Metadata and tolerance

Every indexed geometry column needs exactly one metadata row, owned by the
table owner:

```sql
INSERT INTO user_sdo_geom_metadata (table_name, column_name, diminfo, srid)
VALUES ('PLACES', 'GEOM',
  SDO_DIM_ARRAY(
    SDO_DIM_ELEMENT('Longitude', -180, 180, 0.05),
    SDO_DIM_ELEMENT('Latitude',   -90,  90, 0.05)),
  4326);
COMMIT;
```

- Views: `USER_SDO_GEOM_METADATA`, `ALL_…`, `DBA_…`. Helpers:
  `SDO_UTIL.INSERT_SDO_GEOM_METADATA`, `SDO_UTIL.DELETE_SDO_GEOM_METADATA`
  (prefer plain DML in deployment scripts: it is reviewable and idempotent
  with a guard).
- Dimension bounds: for geodetic CRSs use the full `-180/180, -90/90`.
  For projected data use bounds comfortably covering the data extent plus
  growth; bounds that clip real data corrupt index behaviour. Bounds are
  **not** a check constraint — enforce extent with validation jobs.
- **Tolerance semantics (frequently gotten wrong):**
  - Geodetic CRS (degrees stored): tolerance is in **metres**, minimum
    effective 0.05 m for several `SDO_GEOM` operations. `0.05` above means
    5 cm, not 0.05 degrees.
  - Projected/local CRS: tolerance is in CRS units (usually metres);
    `0.005` = 5 mm is a typical survey-grade value, `0.5`–`1` suits
    coarse national datasets. Match tolerance to source accuracy: too
    small → false invalids and sliver polygons; too large → merged
    vertices, collapsed narrow features, wrong relate answers.
  - The same tolerance must be used consistently for validation, relate,
    buffer and overlay on a layer, or results contradict each other.
    Read it from metadata (`SDO_TOLERANCE` SQL function exists in newer
    releases — verify) instead of hard-coding per query.
- Changing metadata tolerance after index creation requires index rebuild
  to take full effect; treat it as a schema change with a maintenance plan.
- One SRID per column in practice: mixed-SRID columns break operators and
  aggregates. Split columns/tables per CRS, or normalize at ingest.

## 3. Spatial index: SPATIAL_INDEX_V2

```sql
CREATE INDEX places_geom_sidx ON places (geom)
  INDEXTYPE IS MDSYS.SPATIAL_INDEX_V2
  PARAMETERS ('sdo_indx_dims=2 tablespace=GIS_IDX');
```

- `SPATIAL_INDEX_V2` is the R-tree indextype from 12c onward;
  `SPATIAL_INDEX` is the pre-12c form (also covers legacy quadtree).
  On 11g targets use `SPATIAL_INDEX` and expect quadtree parameters
  (`sdo_level`, `sdo_numtiles`) in old estates — plan migration, quadtree
  is legacy.
- Useful parameters (verify spelling/support per release):
  `sdo_indx_dims=2|3|4` (index only first N dims; 2 is right for lon/lat
  even if z stored), `tablespace=`, `work_tablespace=`,
  `sdo_rtr_pctfree=`, `layer_gtype=` (declare homogeneous type, e.g.
  `POINT`, for optimizations and stricter checks), `sdo_dml_batch_size=`
  (deferred R-tree maintenance batching on heavy DML),
  `sdo_index_version=` in upgrade scenarios.
- Partitioned tables: local spatial indexes per partition; global spatial
  index support and partition-exchange workflows have release-specific
  rules — test exchange + index validity before designing around it.
- After bulk load / direct-path insert / partition exchange, check index
  status (`USER_INDEXES.STATUS`, `USER_SDO_INDEX_INFO`,
  `USER_SDO_INDEX_METADATA`) and rebuild if `UNUSABLE`; operators against
  an unusable index error rather than silently scanning.
- Function-based spatial index: index an expression
  (e.g. `SDO_CS.TRANSFORM(geom, 32633)`) only with matching metadata for
  the expression and a query that repeats the expression verbatim.
  Prefer a stored transformed column + trigger/generated maintenance:
  clearer lineage, easier statistics.
- Statistics: gather table/index stats after load; spatial selectivity
  estimation depends on index metadata. A correct query with a bad plan is
  usually stale stats, missing metadata, or a predicate the optimizer
  cannot match to the index (function wrapping the column, implicit
  conversion, OR-ed spatial predicates).
- DML cost: every geometry update maintains the R-tree. For bulk geometry
  refresh, compare (a) update in place, (b) drop index → load → rebuild
  (parallel where licensed/available), (c) partition exchange. Measure;
  do not cargo-cult.

## 4. Operators (WHERE clause, index-driven)

General form: `SDO_OPERATOR(geom_col, query_geom [, param_string]) = 'TRUE'`.
The indexed column must appear bare (no function wrapper) for index use.
Common parameter-string keys: `querytype=WINDOW|JOIN`, `mask=…`,
`distance=… unit=…`, `sdo_num_res=…`, `sdo_batch_size=…`,
`sdo_indx_dims=…`. Parameter strings are not bind-friendly in all forms;
validate any concatenated value (distance, mask) against an allow-list —
never concatenate raw user input into an operator parameter string.

Pre-19c, operators effectively require a spatial index. From 19c, several
operators can run without an index (correct but scanning; intended for
small tables/ad-hoc). `-- REQUIRES: 19c+` for index-less operator use;
an index remains the production default at any size that matters.

### Primary filter vs exact

- `SDO_FILTER(geom, query [, 'querytype=WINDOW'])` — MBR (minimum bounding
  rectangle) overlap only. Fast, approximate, false positives expected.
  Use as a pre-filter before an expensive exact predicate, or alone only
  when MBR semantics are genuinely what the business asked (map viewport
  rendering is the classic legitimate case).
- Exact operators below do primary + secondary (exact geometry) filtering.

### Relationship operators

| Operator | Meaning (geom1 vs geom2) |
|---|---|
| `SDO_ANYINTERACT(g1,g2)` | any interaction at all (not disjoint) |
| `SDO_CONTAINS(g1,g2)` | g1 fully contains g2 (boundary contact rules apply) |
| `SDO_INSIDE(g1,g2)` | g1 fully inside g2 |
| `SDO_COVEREDBY(g1,g2)` / `SDO_COVERS(g1,g2)` | inside/contains allowing boundary |
| `SDO_TOUCH(g1,g2)` | boundaries meet, interiors disjoint |
| `SDO_ON(g1,g2)` | g1 on boundary of g2 (point/line cases) |
| `SDO_EQUAL(g1,g2)` | same geometry within tolerance |
| `SDO_OVERLAPBDYINTERSECT(g1,g2)` | boundaries intersect, interiors overlap |
| `SDO_OVERLAPBDYDISJOINT(g1,g2)` | interiors overlap, boundaries disjoint |
| `SDO_OVERLAPS(g1,g2)` | either overlap form (verify release) |
| `SDO_RELATE(g1,g2,'mask=…')` | general form; masks combine with `+` |

`SDO_RELATE` masks: `CONTAINS, COVEREDBY, COVERS, DISJOINT, EQUAL, INSIDE,
ON, OVERLAPBDYDISJOINT, OVERLAPBDYINTERSECT, TOUCH, ANYINTERACT`.
Direction matters: `mask=CONTAINS` asks whether the **first** geometry
contains the second; swapping operands in a join silently inverts logic.
Boundary semantics are where expert bugs live: a point exactly on a
polygon edge is `TOUCH`/`ON`, not `INSIDE`; if the business rule is
"in the municipality including border", use `ANYINTERACT` or
`COVEREDBY`-style logic and say so in a comment.

`SDO_JOIN` is a table function for spatial joins between two indexed
layers (returns rowid pairs); useful for large layer-on-layer work where
a plain join with `SDO_RELATE … 'querytype=JOIN'` plans poorly. Compare
plans; do not assume.

### Distance and nearest neighbour

```sql
-- Within 500 m (geodesic on 4326 because unit= is given)
WHERE SDO_WITHIN_DISTANCE(p.geom, :centre, 'distance=500 unit=M') = 'TRUE'

-- 10 nearest, with distance
SELECT p.id, SDO_NN_DISTANCE(1) AS dist_m
FROM   places p
WHERE  SDO_NN(p.geom, :centre, 'sdo_num_res=10 unit=M', 1) = 'TRUE'
ORDER  BY dist_m;
```

- `SDO_WITHIN_DISTANCE(g1, g2, 'distance=D [unit=U]')`: without `unit=` on
  geodetic data the distance is in **degrees** — almost never intended.
  Units include `M, KM, MILE, FOOT` (verify list per release). On projected
  data, distance is in CRS units unless `unit=` converts.
- `SDO_NN(g1, g2, 'sdo_num_res=N [unit=U] [sdo_batch_size=B]', tag)`:
  returns approximately N nearest (ties and batching can return more);
  combine with `ROWNUM`/`FETCH FIRST` after ordering by
  `SDO_NN_DISTANCE(tag)` if exactly N is contractual. The tag (4th argument)
  must match between operator and distance function in the same query;
  `SDO_NN_DISTANCE` outside that pairing is invalid.
- NN with extra attribute filters: the operator finds nearest overall,
  then filters — "10 nearest open pharmacies" needs `sdo_batch_size`
  tuning or a larger `sdo_num_res` + filter + fetch-first, tested with
  realistic selectivity. This is a correctness trap, not just performance.
- Distance is geometry-to-geometry (closest points), not centroid
  distance, unless you explicitly query against centroids.

### Operator examples (original)

```sql
-- Parcels interacting with a flood polygon, exact, indexed
SELECT p.parcel_id
FROM   parcels p, flood_zones f
WHERE  f.zone_id = :zone
AND    SDO_RELATE(p.geom, f.geom,
         'mask=ANYINTERACT querytype=JOIN') = 'TRUE';

-- Viewport pre-filter only (rendering; false positives acceptable)
WHERE SDO_FILTER(p.geom, :viewport_mbr, 'querytype=WINDOW') = 'TRUE'
```

## 5. SDO_GEOM — exact geometry functions

Most take either `(geom, diminfo)` or `(geom, tol)` overloads; two-geometry
forms take `(g1, dim1, g2, dim2)` or `(g1, g2, tol)`. Prefer the diminfo
overload in stored code (tolerance stays in one place: metadata), the tol
overload in ad-hoc analysis. These functions do not use the spatial index:
in a `WHERE` over a big table they scan unless an operator pre-filter
(`SDO_FILTER`/`SDO_RELATE`) narrows rows first.

### Relationships and measurement

| Function | Returns / notes |
|---|---|
| `SDO_GEOM.RELATE(g1, mask, g2, tol)` | `'TRUE'/'FALSE'`; same masks as operator. Also diminfo overload. |
| `SDO_GEOM.WITHIN_DISTANCE(g1, dist, g2, tol [, unit])` | `'TRUE'/'FALSE'` exact check; diminfo overload exists. |
| `SDO_GEOM.SDO_DISTANCE(g1, g2, tol [, unit])` | closest-point distance; `unit=` for geodetic (else degrees). |
| `SDO_GEOM.SDO_AREA(geom, tol [, unit])` | polygon area; geodetic needs `unit=` (e.g. `unit=SQ_M`, verify token) else square degrees. |
| `SDO_GEOM.SDO_LENGTH(geom, tol [, unit])` | line length / polygon perimeter. |
| `SDO_GEOM.SDO_VOLUME(geom, tol)` | 3D solid volume where supported. |
| `SDO_GEOM.SDO_DIAMETER(geom, tol)` / `…_LINE` | longest vertex-pair distance (+ line form); newer — verify release. |
| `SDO_GEOM.SDO_MAXDISTANCE(g1, g2, tol)` / `…_LINE` | farthest-point distance between geometries; verify release. |
| `SDO_GEOM.SDO_CLOSEST_POINTS(g1, dim1, g2, dim2)` | line joining closest points; verify overload per release. |

### Single-geometry derivations

| Function | Returns / notes |
|---|---|
| `SDO_GEOM.SDO_CENTROID(geom, tol)` | centroid point; may fall **outside** concave polygons. |
| `SDO_GEOM.SDO_POINTONSURFACE(geom, tol)` | point guaranteed on surface — use for labels/point-in-polygon seeds. |
| `SDO_GEOM.SDO_MBR(geom)` | minimum bounding rectangle geometry. |
| `SDO_GEOM.SDO_MIN_MBR_ORDINATE(geom, dim)` / `SDO_MAX_…` | MBR ordinate for dimension 1=x, 2=y, … |
| `SDO_GEOM.SDO_BUFFER(geom, dist, tol [, unit/params])` | buffer polygon; negative dist shrinks polygons. Geodetic buffer: use `unit=` and expect densified output; for analytic work buffer in a projected CRS and transform back. |
| `SDO_GEOM.SDO_CONVEXHULL(geom, tol)` | convex hull polygon. |
| `SDO_GEOM.SDO_CONCAVEHULL…`, `SDO_ALPHA_SHAPE` | concave/alpha hulls; newer releases — verify. |
| `SDO_GEOM.SDO_ARC_DENSIFY(geom, tol [, arc_tol])` | arcs/circles → straight-segment approximation; required before transform/geodetic ops. |
| `SDO_GEOM.SDO_MBC(geom)`, `SDO_MBC_CENTER`, `SDO_MBC_RADIUS` | minimum bounding circle family; verify release. |
| `SDO_GEOM.SDO_TRIANGULATE(geom)` | triangulation (collection); verify release/support limits. |
| `SDO_GEOM.SDO_SELF_UNION(geom, tol)` | dissolve self-overlaps in one geometry; verify release. |
| `SDO_GEOM.SDO_WIDTH…` | width measures; verify release. |

### Overlay (two-geometry constructive)

```sql
SDO_GEOM.SDO_INTERSECTION(g1, g2, tol)
SDO_GEOM.SDO_UNION(g1, g2, tol)
SDO_GEOM.SDO_DIFFERENCE(g1, g2, tol)   -- g1 minus g2; order matters
SDO_GEOM.SDO_XOR(g1, g2, tol)          -- symmetric difference
```

Caveats: inputs must be valid at the given tolerance or results are
garbage/errors (validate first, §9); output GTYPE can differ from inputs
(intersection of polygons can yield line/point/collection — handle
`2004` collections downstream); overlay on geodetic data is supported
within limits (size, arcs) — large-area analytic overlay is usually
cleaner in a suitable projected CRS; overlay is CPU-heavy, so pre-filter
with operators and never overlay row-by-row in PL/SQL loops when a set
operation with `SDO_FILTER` pre-filter does the job.

### Validation

```sql
SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT(geom, tol|diminfo
                                       [, conditional] [, flag10g])
-- returns 'TRUE', or error code + context (coordinate/edge/ring), or NULL
-- for unknown-type (2000) geometries.
SDO_GEOM.VALIDATE_LAYER_WITH_CONTEXT(table, column, result_table, commit_interval)
-- procedure; writes (sdo_rowid, result) rows for invalid geometries.
```

Deprecated `VALIDATE_GEOMETRY`/`VALIDATE_LAYER` (no context): do not write
new code on them. Common invalid causes: unclosed ring, duplicate adjacent
vertices (fix: `SDO_UTIL.REMOVE_DUPLICATE_VERTICES`), self-intersecting
ring, wrong ring orientation for the declared etype, ordinate count not
matching GTYPE/elem_info, coordinates outside CRS domain. See §9 for the
quarantine pattern; never silently `RECTIFY` production data without
recording what changed.

## 6. Aggregates

```sql
SDO_AGGR_MBR(geom)                                   -- envelope of a set
SDO_AGGR_UNION(SDOAGGRTYPE(geom, tol))               -- dissolved union
SDO_AGGR_CENTROID(SDOAGGRTYPE(geom, tol))            -- centroid of set
SDO_AGGR_CONVEXHULL(SDOAGGRTYPE(geom, tol))
SDO_AGGR_CONCAT_LINES(SDOAGGRTYPE(geom, tol))        -- join connected lines
SDO_AGGR_SET_UNION(geom)                             -- verify release/form
```

- The `SDOAGGRTYPE(geom, tol)` wrapper carries tolerance into the
  aggregate; forgetting it is a compile-time gift (you notice) — using a
  different tolerance than the layer standard is the silent version.
- `SDO_AGGR_UNION` over thousands of complex polygons is expensive and
  tolerance-sensitive: pre-dissolve in stages (by partition/region),
  simplify only if the business accepts it, and validate the result.
- Aggregates ignore NULL geometries; an all-NULL group returns NULL, not
  an empty geometry. `GROUP BY` keys must be the business grouping —
  spatial grouping (by containing region) is a join first, aggregate second.

```sql
-- Dissolved extent per region (original example)
SELECT region_id,
       SDO_AGGR_UNION(SDOAGGRTYPE(geom, 0.05)) AS dissolved_geom,
       SDO_AGGR_MBR(geom)                     AS extent_geom
FROM   parcels
GROUP  BY region_id;
```

## 7. SDO_CS — coordinate systems and datum transformation

```sql
SDO_CS.TRANSFORM(geom, to_srid)              -- geometry must carry valid SRID
SDO_CS.TRANSFORM(geom, to_srname)            -- exact CRS name form
SDO_CS.TRANSFORM(geom, use_case, to_srid)    -- e.g. 'USE_SPHERICAL' for
                                             -- spherical-math web projections
SDO_CS.TRANSFORM(geom, tfm_plan)             -- explicit transformation plan
SDO_CS.TRANSFORM_LAYER(table, column, to_srid)  -- in-place layer transform;
                                             -- DDL-ish: test, backup, metadata!
SDO_CS.MAP_EPSG_SRID_TO_ORACLE(epsg) / MAP_ORACLE_SRID_TO_EPSG(srid)
SDO_CS.FIND_SRID(...) / FIND_GEOG_CRS / FIND_PROJ_CRS  -- CRS discovery
SDO_CS.DETERMINE_CHAIN(...) / DETERMINE_DEFAULT_CHAIN(src, tgt)
SDO_CS.CREATE_OBVIOUS_EPSG_RULES / DELETE_ALL_EPSG_RULES  -- rule-set admin
SDO_CS.ADD_PREFERENCE_FOR_OP / REVOKE_PREFERENCE_FOR_OP    -- preferred op
SDO_CS.CREATE_CONCATENATED_OP / CREATE_PREF_CONCATENATED_OP / DELETE_OP
SDO_CS.MAKE_2D(geom) / MAKE_3D(geom [, z])   -- dimensionality helpers
SDO_CS.CONVERT_3D_SRID_TO_2D(...)            -- verify overload
SDO_CS.TO_GEOHASH(geom [, precision]) / FROM_GEOHASH(...)
SDO_CS.TO_USNG / FROM_USNG                   -- US grid refs; rarely IT-relevant
SDO_CS.GET_EPSG_DATA_VERSION()               -- which EPSG dataset is loaded
SDO_CS.GENERATE_SCRIPT_FROM_SRID(srid)       -- CRS definition script
```

Expert rules:

- Transformation ≠ relabelling. `UPDATE … SET geom.sdo_srid = 32633`
  corrupts data; `SDO_CS.TRANSFORM` recomputes ordinates. Code review
  should grep for direct `sdo_srid` assignment outside ingest repair.
- Datum matters at metre level: Roma40 (Monte Mario) ↔ WGS84/RDN2008
  shifts are tens to hundreds of metres if ignored, and the *correct*
  transformation (grid-based NTv2-style vs Helmert parameters, area of
  use, accuracy) is specified by the data owner / IGM guidance, not by
  whichever chain the database picks by default. Record in lineage:
  source CRS, target CRS, transformation/operation used, accuracy,
  date, software version. `DETERMINE_DEFAULT_CHAIN` shows what the
  default would do — inspect it before bulk transforms, and pin a
  preferred operation (`ADD_PREFERENCE_FOR_OP`) when the owner mandates one.
- RDN2008 vs WGS84 vs ETRS89 coordinates in Italy agree within roughly a
  metre for most practical purposes, which is exactly why mixing them
  passes casual tests and fails survey/legal ones. Treat them as distinct
  CRSs with documented transformations; "close enough" is a decision to
  record, not a default.
- Axis order again: EPSG registry order for geographic CRSs is lat/lon
  and for EPSG:6707/6708 is northing/easting (N-E); Oracle storage is
  x/y (lon/lat, easting/northing). When exchanging with tools that honour
  registry axis order, test with a known asymmetric point (Rome) in both
  directions. The E-N variants EPSG:7791/7792 exist precisely to avoid
  this ambiguity in GIS exchange — agree with the counterparty which
  code is on the wire.
- Arcs/circles cannot be transformed: densify first (§5). Long lines
  crossing projection boundaries/antimeridian need densification too, or
  the transformed chord cuts corners the original did not.
- `TRANSFORM_LAYER` rewrites a column in place: metadata SRID, index
  rebuild and dependent objects are your responsibility. Prefer
  create-new-column → transform → validate → swap, with rollback.
- Custom CRSs: possible via EPSG-model tables, but a private SRID that
  collides with a future EPSG code is a time bomb. Use documented ranges/
  procedures for your release and register the definition in version control.

## 8. SDO_UTIL — conversion, repair, inspection

### Format conversion

```sql
SDO_UTIL.TO_WKTGEOMETRY(geom)        RETURN CLOB
SDO_UTIL.FROM_WKTGEOMETRY(wkt)       RETURN SDO_GEOMETRY  -- SRID NULL: assign!
SDO_UTIL.TO_WKBGEOMETRY(geom)        RETURN BLOB
SDO_UTIL.FROM_WKBGEOMETRY(wkb)       RETURN SDO_GEOMETRY
SDO_UTIL.VALIDATE_WKTGEOMETRY(wkt) / VALIDATE_WKBGEOMETRY(wkb)
SDO_UTIL.TO_GEOJSON(geom)            -- 12.2+; CLOB form (verify overloads)
SDO_UTIL.FROM_GEOJSON(json [, crs] [, srid DEFAULT 4326])
SDO_UTIL.TO_JSON(geom) / FROM_JSON(...)        -- Oracle JSON geometry form, 19c+
SDO_UTIL.TO_JSON_VARCHAR / TO_GEOJSON_JSON / FROM_GEOJSON_JSON
                                     -- typed-JSON variants; 21c+/23ai, verify
SDO_UTIL.TO_GMLGEOMETRY / FROM_GMLGEOMETRY     -- GML 2.x
SDO_UTIL.TO_GML311GEOMETRY / FROM_GML311GEOMETRY
SDO_UTIL.TO_KMLGEOMETRY / FROM_KMLGEOMETRY
```

- WKT/WKB carry no SRID in these forms: the caller owns CRS assignment.
  GeoJSON is lon/lat WGS84 by specification (RFC 7946); `FROM_GEOJSON`
  defaults SRID 4326 — pass `srid => NULL` only deliberately.
- Precision: WKT round-trips can round ordinates; for archival exchange
  prefer WKB or full-precision text and test round-trip error against
  tolerance. VARCHAR2 variants truncate large geometries — use CLOB forms
  unless size is provably tiny.
- Export validity: a geometry valid in Oracle can still break strict
  GeoJSON consumers (ring orientation, collections, arcs). Densify arcs,
  normalize orientation, and validate the exported artefact, not just
  the source row.

### Inspection and repair

```sql
SDO_UTIL.GETNUMELEM(geom) / GETNUMVERTICES(geom)
SDO_UTIL.GETVERTICES(geom)          -- table of (x, y, z, id, sub_id) rows
SDO_UTIL.EXTRACT(geom, element [, ring])   -- one element as geometry
SDO_UTIL.APPEND(g1, g2)             -- collection of both
SDO_UTIL.REMOVE_DUPLICATE_VERTICES(geom, tol)
SDO_UTIL.RECTIFY_GEOMETRY(geom, tol)       -- fix common invalidities
SDO_UTIL.SIMPLIFY(geom, threshold [, unit])-- Douglas-Peucker-style thinning
SDO_UTIL.DENSIFY_GEOMETRY(geom, diminfo, max_seg_len [, unit])
SDO_UTIL.POLYGONTOLINE(geom) / CONVERT_TO_LRS_GEOM / CONVERT_TO_STD_GEOM
SDO_UTIL.CIRCLE_POLYGON(x, y, r, arc_tol) / ELLIPSE_POLYGON(...)
SDO_UTIL.EXPAND_GEOM(geom, diminfo, dist)  -- verify overload
SDO_UTIL.AFFINETRANSFORMS(geom, diminfo, matrix...)  -- affine; verify form
SDO_UTIL.POINT_AT_BEARING(geom, bearing, dist [, unit])
SDO_UTIL.INTERIOR_POINT(geom)       -- verify vs SDO_POINTONSURFACE per release
SDO_UTIL.LINEAR_KEY(...)            -- legacy space-filling key helpers
SDO_UTIL.INITIALIZE_INDEXES_FOR_TTS / PREPARE_FOR_TTS  -- transportable TS
SDO_UTIL.GET_VECTORTILE(...)        -- MVT vector tiles; 23ai, verify signature
```

Repair discipline: `RECTIFY_GEOMETRY` and `SIMPLIFY` change data.
Rectify only in a pipeline that logs before/after (row id, validation
context, area/length delta) and quarantines rows whose delta exceeds a
threshold. Simplify is a presentation/analysis decision with a stated
threshold in ground units — never simplify the system of record to make
a map faster; keep a derived simplified column.

## 9. Validation and quarantine pattern

Ingest pipeline that survives audit (original pattern):

1. Land raw rows in staging with source CRS, source file/batch id, and
   the geometry **as received** (WKT/WKB text preserved).
2. Convert to `SDO_GEOMETRY`, assign SRID from the declared source CRS,
   transform to the layer CRS with the documented operation (§7).
3. Validate at layer tolerance; also range-check coordinates for the
   expected extent (catches lon/lat swaps validity cannot).
4. Valid rows → production table. Invalid rows → quarantine table with
   validation context, never dropped, never silently rectified.
5. Report counts per batch: received / loaded / quarantined by error code.
   A batch with 0 quarantined and 0 loaded is a failure, not a success.

```sql
-- Quarantine split (original example; tol = layer tolerance, metres on 4326)
INSERT INTO places_quarantine (batch_id, source_id, geom, reason)
SELECT :batch, s.source_id, s.geom,
       SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT(s.geom, 0.05)
FROM   places_staging s
WHERE  s.batch_id = :batch
AND    SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT(s.geom, 0.05) <> 'TRUE';
```

Layer-wide audit after bulk loads/upgrades:
`VALIDATE_LAYER_WITH_CONTEXT` into a results table, then join back on
`sdo_rowid`. Schedule it; invalid geometries degrade operators and
overlay long before anyone notices visually. Also audit: metadata rows
without indexes, indexes without metadata, mixed SRIDs in a column
(`SELECT sdo_srid, COUNT(*) … GROUP BY`), GTYPE distribution vs declared
`layer_gtype`, NULL-geometry rate per source.

## 10. SDO_TUNE — index and layer diagnostics

```sql
SDO_TUNE.EXTENT_OF(table, column)            -- layer MBR geometry
SDO_TUNE.AVERAGE_MBR(table, column)          -- typical feature MBR
SDO_TUNE.MIX_INFO(table, column)             -- geometry type mix
SDO_TUNE.QUALITY_DEGRADATION(table, index)   -- R-tree quality indicator
SDO_TUNE.ESTIMATE_TILING_LEVEL / ESTIMATE_TILING_TIME /
         ESTIMATE_TOTAL_NUMTILES             -- legacy quadtree sizing
SDO_TUNE.ESTIMATE_INDEX_PERFORMANCE(...)     -- verify signature per release
SDO_TUNE.HISTOGRAM_ANALYSIS(...)             -- verify per release
SDO_TUNE.ANALYZE_RTREE(...)                  -- R-tree analysis; verify form
```

Use before blaming the optimizer: extent vs metadata bounds, average MBR
vs query window (huge features in an R-tree hurt every query — consider
separate layers by feature size/type), quality degradation after heavy
DML (rebuild candidate), type mix vs `layer_gtype`. Quadtree estimators
are legacy-estate tools; new indexes are R-tree (`SPATIAL_INDEX_V2`).

## 11. Common SRIDs (EPSG subset)

Small original subset for Italian/European work. Codes and names are
facts from the EPSG Geodetic Parameter Dataset; attribution and conditions
in `THIRD_PARTY_NOTICES.md`. Always confirm the CRS definition and area
of use in the EPSG registry / `SDO_COORD_REF_SYS` for your loaded EPSG
dataset version (`SDO_CS.GET_EPSG_DATA_VERSION`).

| EPSG | CRS (short name) | Type / units | Typical use & caveat |
|---|---|---|---|
| 4326 | WGS 84 | geographic, degrees | GPS/web exchange; Oracle stores lon/lat. Area/distance need `unit=` or projection. |
| 3857 | WGS 84 / Pseudo-Mercator | projected, metres | Web tiles only. Distances/areas badly distorted away from equator; never for measurement or legal data. Spherical-math lineage: see `USE_SPHERICAL`. |
| 32632 | WGS 84 / UTM zone 32N | projected, metres | Italy west of 12°E (approx.); measurement-grade within zone. |
| 32633 | WGS 84 / UTM zone 33N | projected, metres | Italy 12°E–18°E (approx.); Rome sits just east of the 12°E boundary. |
| 3003 | Monte Mario / Italy zone 1 | projected, metres | Legacy Roma40 Gauss-Boaga West; eastings carry leading 1. Datum shift required to modern CRSs. |
| 3004 | Monte Mario / Italy zone 2 | projected, metres | Legacy Roma40 Gauss-Boaga East; eastings carry leading 2. Cadastral/legacy archives. |
| 6707 | RDN2008 / UTM zone 32N (N-E) | projected, metres | Official Italian frame, west; registry axis order N-E — see §7. E-N twin: 7791. |
| 6708 | RDN2008 / UTM zone 33N (N-E) | projected, metres | Official Italian frame, centre-east; registry axis order N-E. E-N twin: 7792. |
| 4258 | ETRS89 | geographic, degrees | European official geographic CRS; registry axis order lat/lon, Oracle stores lon/lat. |

Selection guidance: store exchange data in 4326, measure/buffer/overlay
in the UTM/RDN2008 zone covering the area, keep legacy 3003/3004 only as
source-faithful archive with documented transformation to modern CRS,
and treat 3857 as a rendering artefact. Crossing a UTM zone boundary:
pick the zone of the data centroid/owner standard and document distortion,
or work geodetically with `unit=` — do not silently mix zones in one column.

## 12. Packages beyond the core (know they exist, check licensing)

| Package | Domain |
|---|---|
| `SDO_LRS` | Linear referencing: measures along routes, dynamic segmentation (`LOCATE_PT`, `CLIP_GEOM_SEGMENT`, …). |
| `SDO_GCDR` | Geocoding/reverse geocoding; needs geocoder data loaded and kept current. |
| `SDO_NET` | Network data model (nodes/links, path analysis). |
| `SDO_TOPO` | Topology data model (shared edges/faces). |
| `SDO_GEOR` | GeoRaster storage and processing. |
| `SDO_PC` | Point clouds. |
| `SDO_SAM` | Spatial analysis/mining helpers (clustering, binning). |
| `SDO_MIGRATE` | Migrate legacy spatial metadata/formats on upgrade (`TO_CURRENT`). |
| `SDO_3D` | 3D helpers in newer releases — verify name/scope per release. |

### Locator vs Spatial licensing

- Pre-19c: **Oracle Locator** (included with the database) covered the
  core: `SDO_GEOMETRY`, spatial indexing, operators, `SDO_GEOM`,
  aggregates, `SDO_CS` transformation. The full **Spatial (and Graph)**
  option — Enterprise Edition, separately priced — added LRS, geocoding,
  GeoRaster, network, topology, point cloud, 3D and web services.
  Using an option feature on a Locator-only estate was a licensing
  exposure even though the code ran.
- From **19c**: all Spatial and Graph capabilities are available with
  both Enterprise Edition and Standard Edition 2; Oracle removed the
  Locator distinction from the documentation. Historical usage on
  pre-19c databases is a separate contractual question — this reference
  is not licensing advice.
- Practical rule: on 11g/12c/18c targets, gate advanced packages above
  behind an explicit licensing check for that estate; on 19c+ record
  edition/version and move on. Cloud/Autonomous variants have their own
  feature matrices (some 3D functions excluded on serverless) — verify.

## 13. H3 in 23ai

`-- REQUIRES: 23ai+`. H3 is a hexagonal hierarchical grid (resolutions
0–15, computed in WGS84) for bucketing/aggregating point data and map
visualization — an analytics index, not a replacement for the R-tree
spatial index or for exact geometry predicates.

```sql
SDO_UTIL.H3_KEY(longitude, latitude [, resolution DEFAULT 15]) RETURN RAW
SDO_UTIL.H3_KEY(point_geom [, resolution]) RETURN RAW  -- geodetic point;
                                  -- non-4326 input is transformed to 4326
SDO_UTIL.H3_BOUNDARY(h3_key)        -- cell polygon geometry
SDO_UTIL.H3_CENTER(h3_key)          -- cell centre point
SDO_UTIL.H3_RESOLUTION(h3_key) / H3_BASE_CELL(h3_key) / H3_HEX_AREA(...)
SDO_UTIL.H3_GRID_DISK(h3_key, k)    -- cells within grid distance k (TABLE)
SDO_UTIL.H3_POLYGON_TO_CELLS(geom, resolution [, mask])  -- CENTROID default;
                                  -- CONTAINS / ANYINTERACT masks; TABLE form
SDO_UTIL.H3_COMPACT_CELLS / H3_UNCOMPACT_CELLS(set, resolution)
SDO_UTIL.H3_STRING_TO_INT / H3_INT_TO_STRING  -- RAW <-> NUMBER forms
SDO_UTIL.H3SUM_CREATE_TABLE(...)    -- pre-aggregated H3 summary table
SDO_UTIL.H3SUM_AS_TABLE / H3SUM_GET_CURSOR / H3SUM_VECTORTILE(...)
SDO_UTIL.H3SUM_ESTIMATE_RESOLUTION(...)
```

Caveats: verify lon/lat argument order for the scalar `H3_KEY` overload
against your release with a known point (Rome) before bulk use — prefer
the geometry overload, which cannot swap silently. Resolution choice is
an analysis decision (cell size vs count vs disclosure risk for sparse
data); aggregates over H3 cells must state resolution and mask.
Pentagon cells (12 per level) and non-exact subdivision mean cell areas
vary: use `H3_HEX_AREA` rather than assuming uniform area in density math.
Guard all H3 code with `-- REQUIRES: 23ai+` and keep a non-H3 fallback
(grid binning via `SDO_CS.TO_GEOHASH` or projected coordinates) for
19c-and-below targets.

## 14. Version notes 11g → 23ai (spatial-relevant)

| Release | What changes for this reference |
|---|---|
| 11g | `SPATIAL_INDEX` (R-tree + legacy quadtree), Locator/Spatial split applies, no GeoJSON. Baseline for legacy estates. |
| 12c | `SPATIAL_INDEX_V2` R-tree indextype; GeoJSON conversion in 12.2; multitenant considerations for MDSYS objects. |
| 18c | Incremental; Locator/Spatial split still applies pre-19c. |
| 19c | Locator distinction removed (EE + SE2); operators usable without index (scan) for small/ad-hoc; Oracle JSON geometry form alongside GeoJSON. Long-term-support baseline. |
| 21c | Native JSON type interactions; typed-JSON geometry variants begin — verify per function. |
| 23ai | H3 functions and H3 summary/vector-tile support, `GET_VECTORTILE`; SQL BOOLEAN etc. affect surrounding PL/SQL, not geometry semantics. |

Deprecations to grep for in legacy code: `VALIDATE_GEOMETRY` (no-context),
quadtree index parameters, `SDO_POINTINPOLYGON`-era helpers, direct
`MDSYS` table DML (never modify MDSYS objects outside documented
procedures), and hard-coded tolerance literals scattered per query.

## 15. Review checklist (spatial change)

- [ ] CRS declared, SRID consistent (column, metadata, every row), axis
      order tested with a known point.
- [ ] Tolerance stated with units, sourced from metadata, matched to
      source accuracy; geodetic tolerance understood as metres.
- [ ] Metadata row + `SPATIAL_INDEX_V2` index present, status valid,
      statistics gathered; operator predicates index-matchable.
- [ ] Exact vs MBR semantics intentional (`SDO_FILTER` only where
      approximate is correct); boundary cases (touch/on/coveredby) decided.
- [ ] Distances/areas carry `unit=` on geodetic data; no degree arithmetic.
- [ ] NN exact-count and filtered-NN behaviour tested, not assumed.
- [ ] Validation + quarantine on ingest; rectify/simplify logged with deltas.
- [ ] Transformations documented (operation, accuracy, lineage); no
      SRID relabelling; arcs densified before transform.
- [ ] Version markers (`-- REQUIRES:`) on 12.2+/19c+/23ai-only calls;
      licensing checked for advanced packages on pre-19c estates.
- [ ] Export format validated as artefact (orientation, precision, SRID
      assignment on re-import).
