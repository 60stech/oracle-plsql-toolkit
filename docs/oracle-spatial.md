# Oracle Spatial — SDO_GEOMETRY best practices / Buone pratiche

For GIS workloads on Oracle Spatial (Locator in Standard Edition, full
Spatial in Enterprise / included in newer Autonomous offerings — verify
licensing for your edition and version).

Per carichi GIS su Oracle Spatial (Locator in Standard Edition, Spatial
completo in Enterprise / incluso in alcune offerte Autonomous — verifica
licenza per edizione e versione).

## 1. SRID discipline — the rule that prevents silent corruption

- **One SRID per geometry column**, declared in `USER_SDO_GEOM_METADATA`
  and enforced by check/trigger or application rule. Mixed SRIDs in one
  column break indexes and return wrong distances without errors.
- Common SRIDs: `4326` WGS84 lon/lat (GPS, GeoJSON), `3857` Web Mercator
  (web maps, distorted areas — never measure area/distance for legal use),
  `3003/3004` Monte Mario Italy zones, `32632/32633` UTM 32N/33N (metres,
  good for Italian metric work), `6707/6708` RDN2008 geographic/projected.
  Confirm the EPSG code with the data provider; "WGS84" alone is ambiguous.
- Axis order: Oracle `SDO_POINT.X` = longitude/easting, `Y` = latitude/
  northing for geographic SRIDs in SDO_GEOMETRY storage. GeoJSON and many
  APIs also use lon,lat; WMS 1.3.0 with EPSG:4326 uses lat,lon — the classic
  swapped-coordinate bug. Test with a known landmark.
- Transform explicitly: `SDO_CS.TRANSFORM(geom, 32632)`. Never relabel an
  SRID (`SDO_SRID := ...`) unless you are fixing metadata you have proven
  wrong — relabelling without transforming corrupts data silently.
- Densify before transforming long lines/polygons across projections when
  accuracy matters (`SDO_GEOM.SDO_ARC_DENSIFY` / transform with tolerance).

## 2. Geometry construction

```sql
-- Point (lon, lat), SRID 4326
SDO_GEOMETRY(2001, 4326, SDO_POINT_TYPE(12.4964, 41.9028, NULL), NULL, NULL)

-- Polygon from ordinates: gtype 2003, elem_info (1,1003,1) exterior ring
SDO_GEOMETRY(2003, 4326, NULL,
  SDO_ELEM_INFO_ARRAY(1, 1003, 1),
  SDO_ORDINATE_ARRAY(lon1,lat1, lon2,lat2, ..., lon1,lat1))  -- closed ring
```

- `SDO_GTYPE`: `2001` point, `2002` line, `2003` polygon, `2004`
  collection, `2005` multipoint, `2006` multiline, `2007` multipolygon.
  First digit = dimensions (2/3/4), last = type.
- Rings must close (first = last ordinate), exterior ring counter-clockwise
  and holes clockwise for geodetic data (Oracle orientation rules); wrong
  orientation on geodetic polygons can invert the area (planet-sized polygon).
- Prefer constructors/`SDO_UTIL.FROM_WKTGEOMETRY`, `FROM_GEOJSON` (12c+;
  richer in 19c/23ai) over hand-built ordinate arrays in application code.
  WKT via `SDO_UTIL.TO_WKTGEOMETRY`, GeoJSON via `SDO_UTIL.TO_GEOJSON`.
- 3D: `3001` etc. with LRS measures (`SDO_LRS`) only when you truly need
  linear referencing; otherwise store Z as attribute to keep indexes simple.

## 3. Metadata and spatial indexes

Spatial index creation **requires** metadata first:

```sql
INSERT INTO user_sdo_geom_metadata (table_name, column_name, diminfo, srid)
VALUES ('ASSETS', 'GEOM',
  SDO_DIM_ARRAY(
    SDO_DIM_ELEMENT('X', -180, 180, 0.005),   -- tolerance in degrees (4326)
    SDO_DIM_ELEMENT('Y',  -90,  90, 0.005)),
  4326);
COMMIT;

CREATE INDEX assets_geom_sidx ON assets(geom)
  INDEXTYPE IS MDSYS.SPATIAL_INDEX_V2;   -- V2 preferred 12c+; SPATIAL_INDEX on 11g
```

- Tolerance: in coordinate units (degrees for 4326 ≈ 0.005° ~ 500 m is too
  coarse for cadastral work; 0.0000005–0.00005 typical). For projected SRIDs
  tolerance is in metres (0.005–0.05 m typical). Tolerance affects
  validation, index and operator results — set it deliberately, document it.
- Bounds in diminfo must cover your data extent; wrong bounds degrade or
  break index usage for geodetic data.
- Rebuild/maintain: `ALTER INDEX ... REBUILD` after bulk loads; check
  `USER_SDO_INDEX_INFO`, monitor index size vs table size.
- Partitioned spatial indexes for very large tables (local indexes);
  test operator performance per partition pruning.
- Function-based spatial index when filtering on transformed geometry
  (e.g. index on `SDO_CS.TRANSFORM(geom,32632)`) instead of transforming
  in every query — transformation in WHERE defeats the plain index.

## 4. Query operators — use the index, then refine

Two-step model: primary filter (index, approximate) + secondary filter
(exact). Operators do both when written correctly:

```sql
-- Within 1 km of a point (distance in metres for geodetic SRID)
SELECT a.id
  FROM assets a
 WHERE SDO_WITHIN_DISTANCE(a.geom,
         SDO_GEOMETRY(2001,4326,SDO_POINT_TYPE(12.4964,41.9028,NULL),NULL,NULL),
         'distance=1000 unit=M') = 'TRUE';

-- Intersecting a polygon, with the mandatory hint pattern on old versions
SELECT a.id FROM assets a
 WHERE SDO_RELATE(a.geom, :query_geom, 'mask=ANYINTERACT querytype=WINDOW') = 'TRUE';

-- Nearest neighbours
SELECT a.id, SDO_NN_DISTANCE(1) dist
  FROM assets a
 WHERE SDO_NN(a.geom, :point, 'sdo_num_res=10 unit=M', 1) = 'TRUE'
 ORDER BY dist;
```

- `SDO_FILTER` = primary only (fast, false positives); `SDO_RELATE` /
  `SDO_ANYINTERACT` / `SDO_CONTAINS` / `SDO_INSIDE` / `SDO_TOUCH` = exact.
- `SDO_WITHIN_DISTANCE` and `SDO_NN` need the spatial index; without it
  they error or crawl. `SDO_NN` requires `SDO_NN_DISTANCE` ancillary usage
  rules (same query block, numbered).
- Distance/area functions: `SDO_GEOM.SDO_DISTANCE`, `SDO_AREA`,
  `SDO_LENGTH` with `unit=` parameter; for geodetic SRIDs results are
  geodesic — do not compute Euclidean distance on degrees.
- Buffer/union/intersection: `SDO_GEOM.SDO_BUFFER`, `SDO_UNION`,
  `SDO_INTERSECTION`, `SDO_DIFFERENCE`. Expensive: filter with index first,
  then apply geometry algebra to the small candidate set.
- Never wrap the indexed column in a function in the predicate
  (`WHERE SDO_GEOM.SDO_AREA(a.geom)=...` cannot use the spatial index).

## 5. Validation and repair

```sql
-- Validate one geometry (returns TRUE or error code text)
SELECT SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT(geom, 0.005) FROM assets;

-- Whole layer validation into a results table
EXEC SDO_GEOM.VALIDATE_LAYER_WITH_CONTEXT('ASSETS','GEOM','ASSETS_VAL', 0.005);
```

- Common errors: `13349` self-intersecting polygon, `13356` duplicate
  points, `13367` wrong ring orientation, `13348` ring not closed,
  `13343` too few points. Fix at ingest, not in every query.
- Repair tools: `SDO_UTIL.RECTIFY_GEOMETRY` (fixes orientation/duplicates,
  use with care — it can change area), `SDO_UTIL.REMOVE_DUPLICATE_VERTICES`,
  `SDO_GEOM.SDO_UNION` with itself for some self-intersections. Always keep
  the original geometry and log what repair changed.
- Ingest pipeline: parse → set/verify SRID → validate → repair or quarantine
  → transform to storage SRID → insert → index maintenance. Reject or
  quarantine invalid geometries; never load them silently.
- `SDO_GEOM.VALIDATE_GEOMETRY` needs the tolerance matching metadata.

## 6. Performance checklist

- Spatial index exists, metadata correct, statistics gathered
  (`DBMS_STATS.GATHER_TABLE_STATS` with spatial index awareness).
- Predicates use operators on the raw indexed column; candidate set small
  before `SDO_GEOM.*` algebra.
- Bulk load: disable/drop index, load, rebuild; or use direct-path with
  index maintenance measured. `SDO_TUNE` utilities for index tuning.
- Simplify geometries for display (`SDO_UTIL.SIMPLIFY` / VW algorithm)
  instead of shipping full-resolution polygons to web maps.
- Cache transformed/simplified copies in separate columns with their own
  indexes when the same transform runs in every request.
- Watch LOB storage for large geometries: SecureFiles, chunk size,
  `PCTVERSION`/retention for update-heavy layers.

## 7. Version notes

- 11g: `SPATIAL_INDEX`, GeoRaster, network data model; no GeoJSON native
  functions — parse in application layer.
- 12c: `SPATIAL_INDEX_V2`, JSON/GeoJSON support begins, spatial in
  multitenant PDBs.
- 18c/19c: richer GeoJSON (`SDO_UTIL.FROM_GEOJSON/TO_GEOJSON`), vector
  tiles support grows, `SDO_GEOM` performance improvements.
- 21c/23ai: spatial in Autonomous Database by default, H3 indexing
  functions (23ai), improved GeoJSON and spatial aggregation; verify
  function availability per patch level before coding against them.

## 8. Testing spatial code (utPLSQL)

- Fixtures: known point/polygon with hand-verified area/distance
  (e.g. Rome Colosseum 12.4922,41.8902) — assert with tolerance ranges,
  never exact float equality.
- Test SRID rejection: inserting wrong-SRID geometry must fail your guard.
- Test invalid geometry quarantine path (self-intersecting bow-tie polygon).
- Test operator results on a tiny known dataset (inside/outside/touching).
