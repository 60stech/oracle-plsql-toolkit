# Expert / certification-grade checklist

Aligned to the competencies expected of an expert/certified Oracle PL/SQL
developer (not an Oracle exam dump and not a certification claim).

- [ ] Can explain definer vs invoker rights and role behaviour without notes
- [ ] Dynamic SQL: binds for values, `DBMS_ASSERT` for identifiers, DBMS_SQL
      vs EXECUTE IMMEDIATE trade-offs, second-order injection reviewed
- [ ] Collections: associative arrays, nested tables, VARRAY, `TABLE()`,
      multiset operations, bulk collect limits and `SAVE EXCEPTIONS`
- [ ] Object types, pipelined/table functions, `DETERMINISTIC`, `RESULT_CACHE`
      invalidation semantics per version
- [ ] Triggers: compound triggers, mutating-table avoidance, FOLLOWS/PRECEDES,
      when a trigger is the wrong tool
- [ ] Exceptions: named exceptions, `PRAGMA EXCEPTION_INIT`, error registry,
      `FORMAT_ERROR_BACKTRACE` vs `FORMAT_CALL_STACK`
- [ ] Performance: read actual plans, cardinality feedback, adaptive plans,
      histograms, extended statistics, SQL Plan Management, AWR/ASH basics
- [ ] Security: VPD/RLS, redaction, unified auditing, least privilege,
      secure application roles, credential handling
- [ ] Spatial: SDO_GEOMETRY model, GTYPE, SRID/datum, tolerance, spatial
      index parameters, operators vs functions, validation/repair, LRS basics,
      geocoding, raster/network/topology licensing boundaries
- [ ] Release: idempotent deploy, rollback tested, invalid-object check,
      edition-based redefinition where used, utPLSQL suite green on target
