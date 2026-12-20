# Oracle Spatial checklist / Checklist Oracle Spatial

- [ ] One SRID per geometry column, declared in USER_SDO_GEOM_METADATA
- [ ] Axis order tested with a known landmark (lon,lat vs lat,lon)
- [ ] Tolerance chosen deliberately (degrees vs metres) and documented
- [ ] Diminfo bounds cover real data extent
- [ ] Spatial index exists (SPATIAL_INDEX_V2 on 12c+) and is valid
- [ ] Ingest validates geometry; invalid rows quarantined, not loaded silently
- [ ] Repairs (RECTIFY_GEOMETRY etc.) logged, original geometry preserved
- [ ] Queries use SDO_WITHIN_DISTANCE / SDO_RELATE / SDO_NN on raw indexed column
- [ ] No function wrapping indexed geometry in predicates
- [ ] Distances/areas use unit= and geodesic functions, never Euclidean on degrees
- [ ] Transforms explicit via SDO_CS.TRANSFORM; no SRID relabelling
- [ ] Display geometries simplified; full resolution kept in storage column
- [ ] utPLSQL fixtures with known coordinates and tolerance-based asserts
