# Performance checklist / Checklist performance
- [ ] Execution plan read with actual rows (DBMS_XPLAN.DISPLAY_CURSOR)
- [ ] Set-based SQL; FORALL/BULK COLLECT only where row logic is required
- [ ] No COMMIT inside loops; transaction owned by caller
- [ ] Bind variables everywhere; no literal SQL flooding shared pool
- [ ] No implicit conversions on indexed columns (types match)
- [ ] Pagination syntax matches version (FETCH FIRST 12c+, ROWNUM 11g)
- [ ] Hints justified with evidence + date comment, or removed
- [ ] Before/after measured (elapsed, buffer gets), not adjectives
