# Oracle SQL / PL/SQL — expert function & package reference

Original quick reference for experienced Oracle developers, covering the
SQL functions, PL/SQL constructs and built-in packages in common expert use.
Every entry is a short original summary: signature sketch, return value,
exceptions, caveats, version floor and, where useful, a brief original
example. It is **not** a copy of Oracle documentation and does not replace
it: confirm behaviour, defaults, privileges and licensing at your exact
release/patch level in the official books linked from
[`docs/oracle-official-references.md`](oracle-official-references.md)
(SQL Language Reference `sqlrf/`, PL/SQL Language Reference `lnpls/`,
PL/SQL Packages and Types Reference `arpls/`).

## How to read this file

- **Floor** = earliest release line where the feature is generally
  available (11g, 12c, 18c, 19c, 21c, 23ai). It is a floor, not a guarantee:
  patch level, edition, options, compatibility parameter and privileges can
  still block it. Where a floor is uncertain it is marked *verify*.
- Signatures are sketches: optional parts in `[...]`, alternatives with `|`.
  Argument names are descriptive, not necessarily Oracle's parameter names.
- `NULL` semantics are called out explicitly because they are the most
  common source of silent wrong results.
- Examples are minimal and original; adapt names, binds and error handling.

### Version-floor map (selected)

| Release | Notable additions relevant here |
|---|---|
| 11g (11.2) | `REGEXP_COUNT`, `LISTAGG`, `PIVOT/UNPIVOT`, recursive `WITH`, `NTH_VALUE`, `SKIP LOCKED`, `DBMS_PARALLEL_EXECUTE`, network ACLs for `UTL_HTTP`, `APPROX`-predecessors none, adaptive features none |
| 12c (12.1/12.2) | JSON SQL functions (12.1.0.2+), `MATCH_RECOGNIZE`, `APPROX_COUNT_DISTINCT`, identity columns, `VALIDATE_CONVERSION` + `DEFAULT ... ON CONVERSION ERROR` (12.2), JSON constructors/`LISTAGG ... ON OVERFLOW` (12.2), collation support (12.2), `DBMS_UTILITY.EXPAND_SQL_TEXT` (12.2) |
| 18c | `DBMS_SESSION.SLEEP`, polymorphic table functions, private temporary tables, `JSON_EQUAL` (18c, *verify*), approximate top-N (`APPROX_RANK` family, *verify*), qualified expressions |
| 19c | Long-term support baseline for many estates; `JSON_MERGEPATCH` (*verify*), automatic indexing (Exadata/ADB contexts), `DBMS_STATS` enhancements |
| 21c | Native `JSON` data type, `JSON_TRANSFORM` (*verify*), blockchain/immutable tables (niche), SQL macros |
| 23ai | SQL `BOOLEAN` type, JSON Relational Duality Views, `RETURNING OLD/NEW`, `IF EXISTS` DDL guards (*verify* scope), vector type/search, `DBMS_*` additions — always check the 23ai book for your RU |

---

## 1. Strings and regular expressions

### Core scalar functions

- `LENGTH(src) -> NUMBER` — character count; `NULL` if `src` is `NULL`.
  Variants: `LENGTHB` bytes, `LENGTHC` Unicode code points, `LENGTH2/4`
  UTF-16/32 code units. Caveat: `''` **is** `NULL` in Oracle SQL, so
  `LENGTH('')` is `NULL`, never 0.
- `SUBSTR(src, pos [, len])` — 1-based; negative `pos` counts from the end;
  `pos = 0` behaves as 1. `SUBSTRB/C/2/4` mirror the `LENGTH` variants.
  Returns `NULL` for empty result. Caveat: byte variants can split a
  multibyte character.
- `INSTR(src, sub [, pos [, occurrence]])` — position of the n-th match,
  0 when absent, `NULL` if any argument is `NULL`. Negative `pos` searches
  backwards. `INSTRB/C/2/4` as above.
- `REPLACE(src, old [, new])` — literal replacement; omitted/`NULL` `new`
  deletes matches. Caveat: `REPLACE(src, NULL)` returns `src` unchanged.
- `TRANSLATE(src, from_chars, to_chars)` — character-by-character mapping;
  characters in `from_chars` with no counterpart in `to_chars` are deleted;
  duplicates in `from_chars`: first mapping wins. Powerful for stripping
  character sets; dangerous when unintended.
- `TRIM([LEADING|TRAILING|BOTH [chars] FROM] src)` — `chars` is a *set* of
  characters, not a substring. `LTRIM/RTRIM(src [, chars])` same set rule.
- `LPAD/RPAD(src, n [, pad])` — pads/truncates to `n` characters (not
  bytes; check multibyte display width separately). If `src` is longer
  than `n` it is truncated.
- `UPPER/LOWER/INITCAP(src)` — linguistic variants `NLS_UPPER/NLS_LOWER/
  NLS_INITCAP(src [, 'NLS_SORT=...'])` for language-specific casing
  (e.g. Turkish i). `INITCAP` capitalises after any non-alphanumeric.
- `CONCAT(a, b)` — two arguments only; prefer `a || b || c`. `NULL`
  operands of `||` are treated as empty, unlike most functions.
- `ASCII(c)`, `CHR(n [USING NCHAR_CS])` — code point conversions; `CHR`
  uses database character set unless `USING NCHAR_CS`.
- `SOUNDEX(src)` — phonetic code, English-oriented; rarely right for
  non-English names. `UTL_MATCH` package offers edit-distance/Jaro-Winkler
  similarity for fuzzy matching.
- `LIKE` with `ESCAPE`: `col LIKE '10!%' ESCAPE '!'` matches a literal `%`.
  `_` matches one character. Case-sensitive; for case-insensitive search
  consider a function-based index on `UPPER(col)` or collation (12.2+:
  `COLLATE BINARY_CI` / column collation) rather than `UPPER()` everywhere.
- Comparison caveats: `CHAR` comparison blank-pads, `VARCHAR2` does not;
  mixing types forces implicit conversion. Trailing spaces in `VARCHAR2`
  are significant for `=` but not always for `LIKE`/index range scans.

### Regular expressions (POSIX-ish, Oracle flavour)

- `REGEXP_LIKE(src, pattern [, match_param])` — condition, usable in
  `WHERE`/`CHECK`. `match_param`: `i` case-insensitive, `c` case-sensitive,
  `n` dot matches newline, `m` multiline anchors, `x` ignore whitespace.
- `REGEXP_SUBSTR(src, pattern [, pos [, occurrence [, match_param
  [, subexpr]]]])` — matched text or captured group `subexpr` (11g+ for
  the subexpression argument, *verify*).
- `REGEXP_INSTR(src, pattern [, pos [, occurrence [, return_opt
  [, match_param [, subexpr]]]]])` — start position (`return_opt=0`) or
  position after match (`1`).
- `REGEXP_REPLACE(src, pattern [, replacement [, pos [, occurrence
  [, match_param]]]])` — replacement may use `\1`..`\9` back-references;
  `occurrence=0` replaces all.
- `REGEXP_COUNT(src, pattern [, pos [, match_param]])` — 11g+.
- Caveats: Oracle regex is not PCRE — no lookahead/lookbehind, no lazy
  quantifier support beyond POSIX leftmost-longest rules, `\d \w \s` are
  supported in modern releases but character classes `[[:digit:]]` are the
  portable form; `.` excludes newline unless `n`. Regex on large text is
  CPU-heavy and defeats ordinary indexes; anchor patterns and pre-filter
  with `LIKE`/equality where possible. Invalid pattern raises ORA-12725..
  ORA-12729 family at runtime.

```sql
SELECT REGEXP_SUBSTR('ORD-2026-0042', '[0-9]+', 1, 2) FROM dual;  -- 0042
SELECT REGEXP_REPLACE('a1 b22', '[0-9]+', '#') FROM dual;          -- a# b#
SELECT CASE WHEN REGEXP_LIKE('AB-123', '^[A-Z]{2}-[0-9]{3}$')
            THEN 'ok' END FROM dual;
```

## 2. Numbers and mathematics

- `ROUND(n [, decimals])` — half away from zero (not banker's rounding);
  negative decimals round left of the point. `TRUNC(n [, decimals])`
  truncates toward zero. Date overloads exist (section 3).
- `MOD(m, n)` — remainder with sign of `m`; **`MOD(x, 0)` returns `x`**,
  it does not raise. `REMAINDER(m, n)` — IEEE remainder, sign can differ;
  `REMAINDER(x, 0)` raises ORA-01476.
- `CEIL(n)`, `FLOOR(n)`, `ABS(n)`, `SIGN(n)` (-1/0/1, `NULL` for `NULL`).
- `POWER(m, n)`, `SQRT(n)` (negative raises ORA-01428), `EXP(n)`, `LN(n)`,
  `LOG(base, n)`.
- Trigonometry: `SIN/COS/TAN`, `ASIN/ACOS/ATAN/ATAN2(y, x)`, `SINH/COSH/
  TANH` — radians.
- `BITAND(a, b)` — bitwise AND on integers (converted); there is no
  `BITOR/BITXOR` SQL function — compose with `a + b - BITAND(a,b)` or use
  PL/SQL arithmetic carefully, or `UTL_RAW.BIT_OR/BIT_XOR` on `RAW`.
- `WIDTH_BUCKET(expr, min, max, buckets)` — histogram bucket number;
  values below/above range return 0 / `buckets+1`.
- `NANVL(n, replacement)` — replaces `NaN` (binary float/double).
  `TO_BINARY_FLOAT/TO_BINARY_DOUBLE`, `BINARY_FLOAT_INFINITY` etc. for
  IEEE types; note `NUMBER` is decimal and exact for money, binary types
  are not.
- Division by zero raises ORA-01476 in SQL; guard with
  `x / NULLIF(y, 0)` to get `NULL`, or `CASE`.
- Integer overflow: `PLS_INTEGER` arithmetic raises ORA-01426 on overflow
  (fast, native); `NUMBER` does not overflow in practical ranges but is
  slower in tight PL/SQL loops. `SIMPLE_INTEGER` skips overflow checks —
  only when wraparound is provably impossible/acceptable.
- `DBMS_RANDOM.VALUE` for non-cryptographic randomness (section 14);
  never for tokens/keys.

```sql
SELECT ROUND(2.5), ROUND(-2.5), MOD(10, 0), 10 / NULLIF(0, 0) FROM dual;
-- 3, -3, 10, NULL
```

## 3. Dates, timestamps, intervals, time zones

### Current time

- `SYSDATE` — database server OS date/time, `DATE` (second precision, no
  time zone). `SYSTIMESTAMP` — `TIMESTAMP WITH TIME ZONE` from OS clock.
- `CURRENT_DATE` — session time zone date. `CURRENT_TIMESTAMP` /
  `LOCALTIMESTAMP` — session zone timestamp with/without zone.
- `DBTIMEZONE`, `SESSIONTIMEZONE` — zone names/offsets. Caveat: mixing
  `SYSDATE` (server) and `CURRENT_DATE` (session) in one predicate is a
  classic off-by-hours bug; pick one clock deliberately. Prefer storing
  UTC instants (`TIMESTAMP WITH TIME ZONE` or UTC `TIMESTAMP`) and
  converting at presentation.

### Arithmetic and extraction

- `ADD_MONTHS(d, n)` — end-of-month semantics: if `d` is last day of its
  month, result is last day of target month; also if target month is
  shorter, result clamps to its last day. This surprises: 
  `ADD_MONTHS(DATE '2026-01-30', 1)` → 28 Feb, then `+1` again → 31 Mar.
- `MONTHS_BETWEEN(d1, d2)` — fractional months; integer when same
  day-of-month or both month-ends.
- `LAST_DAY(d)`, `NEXT_DAY(d, weekday_name)` — weekday name is
  NLS-language dependent; pass a number-independent form carefully or set
  `NLS_DATE_LANGUAGE` explicitly.
- `TRUNC(d [, fmt])`, `ROUND(d [, fmt])` — fmt `YYYY`, `MM`, `IW` (ISO
  week), `DD`, `HH24`, `MI`... `TRUNC(d,'IW')` = Monday of ISO week;
  `TRUNC(d,'D')` depends on `NLS_TERRITORY` first weekday — avoid.
- `EXTRACT(field FROM d)` — `YEAR MONTH DAY HOUR MINUTE SECOND`,
  `TIMEZONE_HOUR/MINUTE/REGION/ABBR` for zoned types. No `EXTRACT` for
  week/quarter — derive: `TO_CHAR(d,'IW')`, `TRUNC(d,'Q')`.
- Date `+ n` adds days (fractional allowed); timestamp arithmetic yields
  intervals. `d2 - d1` on `DATE` gives days as `NUMBER`; on timestamps
  gives `INTERVAL DAY TO SECOND`.
- Intervals: `INTERVAL '1-2' YEAR TO MONTH`, `INTERVAL '3 04:05:06' DAY TO
  SECOND`, `NUMTOYMINTERVAL(n, 'YEAR'|'MONTH')`,
  `NUMTODSINTERVAL(n, 'DAY'|'HOUR'|'MINUTE'|'SECOND')`,
  `TO_YMINTERVAL/TO_DSINTERVAL(string)`, `EXTRACT` fields from intervals.
  Caveat: year-month and day-second intervals cannot be mixed in one
  expression without conversion; month arithmetic via intervals does
  **not** have `ADD_MONTHS` clamping (31 Jan + 1 month interval errors or
  rolls per rules — test).
- `TO_CHAR(d, fmt [, nls])` / `TO_DATE/TO_TIMESTAMP[_TZ](s, fmt [, nls])` —
  always explicit format + NLS language for month/day names; `FM` prefix
  suppresses padding; `RR` vs `YY` century windowing; `FX` exact-match
  modifier for strict parsing. Never rely on session `NLS_DATE_FORMAT`.
  ISO output: `TO_CHAR(d,'YYYY-MM-DD"T"HH24:MI:SS')`.

### Time zones

- `FROM_TZ(ts, zone)` attaches a zone to a naive timestamp;
  `ts AT TIME ZONE zone|'UTC'|DBTIMEZONE|SESSIONTIMEZONE` converts;
  `ts AT LOCAL` converts to session zone and drops zone display type.
- `TZ_OFFSET(zone)` — offset at current date (DST-aware for named zones;
  for a specific date use a timestamp conversion instead).
- `SYS_EXTRACT_UTC(ts_tz)` — UTC naive timestamp.
- `NEW_TIME(d, zone1, zone2)` — legacy fixed abbreviations, no DST rules;
  avoid in new code.
- Caveats: nonexistent local times (spring-forward gap) and ambiguous
  times (fall-back overlap) are resolved by Oracle rules that may not match
  your business rule — validate with `AT TIME ZONE` round-trips for
  scheduling code. Zone names (`Europe/Rome`) carry DST; fixed offsets
  (`+02:00`) do not. `TIMESTAMP WITH LOCAL TIME ZONE` normalises to
  `DBTIMEZONE` on storage — changing `DBTIMEZONE` later is painful.

```sql
SELECT TRUNC(SYSDATE, 'IW') AS iso_monday,
       ADD_MONTHS(DATE '2026-01-31', 1) AS feb_end,
       FROM_TZ(TIMESTAMP '2026-06-01 12:00:00', 'Europe/Rome')
         AT TIME ZONE 'UTC' AS utc_noon
FROM dual;
```

## 4. Conversion, NULL logic, conditional expressions

- `TO_NUMBER(s [, fmt [, nls]])` — format models (`9 0 . , $ PR MI S`),
  `NLS_NUMERIC_CHARACTERS` for decimal/group separators. Invalid input
  raises ORA-01722. 12.2+: `TO_NUMBER(s DEFAULT 0 ON CONVERSION ERROR, fmt)`
  and `VALIDATE_CONVERSION(s AS NUMBER, fmt)` returning 1/0 without
  raising — use for dirty-data triage instead of exception-per-row.
- `TO_CHAR(n, fmt [, nls])` — overflow of format width yields `#####`.
- `CAST(expr AS type)` — SQL-standard conversion; also `CAST(multiset AS
  collection_type)`, `CAST(... AS TABLE)`. `CAST` to `VARCHAR2` without
  length in SQL defaults restrictively — always give length.
- `CONVERT(s, dest_charset [, src_charset])` — character set conversion;
  lossy conversions substitute replacement characters silently.
- `HEXTORAW/RAWTOHEX`, `CHARTOROWID/ROWIDTOCHAR`, `TO_CLOB/TO_BLOB`
  (LOB conversions; check floor), `EMPTY_BLOB()/EMPTY_CLOB()` (non-NULL
  empty LOB vs `NULL` LOB distinction matters for `IS NULL` and updates).
- Implicit conversion caveats: comparing `VARCHAR2` column to a number
  converts the **column** (index unusable, ORA-01722 risk on dirty rows);
  comparing `DATE` column to a string uses session NLS format (fragile).
  Convert the literal/bind, never the column.
- `NVL(a, b)` — types must unify; `b` is always evaluated.
  `NVL2(a, if_not_null, if_null)`. `COALESCE(a, b, ...)` — short-circuits,
  first non-NULL, type from first argument rules. Prefer `COALESCE` for
  chains.
- `NULLIF(a, b)` — `NULL` when equal; idiom for divide-by-zero guard and
  sentinel removal. `LNNVL(condition)` — true when condition is false **or
  unknown**; useful in `WHERE` to keep NULL rows deliberately.
- `CASE WHEN cond THEN ... ELSE ... END` / simple `CASE expr WHEN ...` —
  searched form handles NULLs explicitly; simple form uses `=` so
  `CASE x WHEN NULL` never matches. `DECODE` is legacy: it treats
  `NULL = NULL` as true and evaluates lazily, but `CASE` is clearer and
  standard — keep `DECODE` only when maintaining old code.
- `GREATEST/LEAST(a, b, ...)` — return `NULL` if **any** argument is
  `NULL`; all arguments converted to first argument's type. Wrap with
  `COALESCE` per argument if NULLs should be ignored.
- Three-valued logic: `WHERE NOT (x = 1)` excludes rows where `x IS NULL`.
  `IS NULL / IS NOT NULL`, and 23ai `IS TRUE/FALSE/UNKNOWN` for booleans
  (section 13). `COUNT(col)` skips NULLs, `COUNT(*)` does not.
- PL/SQL vs SQL NULL: PL/SQL `BOOLEAN` NULL is "unknown"; `IF NULL THEN`
  takes the ELSE branch. Empty string assignment in PL/SQL is also NULL.

```sql
SELECT COALESCE(NULLIF(0, 0), -1), VALIDATE_CONVERSION('12x' AS NUMBER)
FROM dual;  -- -1, 0   (VALIDATE_CONVERSION: 12.2+)
```

## 5. Aggregates, GROUP BY extensions, analytics/window functions

### Aggregates

- `COUNT(*|col|DISTINCT col)`, `SUM`, `AVG`, `MIN`, `MAX` — all except
  `COUNT(*)` ignore NULLs; `AVG` denominator excludes NULL rows.
- `MEDIAN`, `STDDEV[_POP|_SAMP]`, `VARIANCE[_POP|_SAMP]`, `STATS_MODE`,
  `PERCENTILE_CONT(f) WITHIN GROUP (ORDER BY x)` (interpolated),
  `PERCENTILE_DISC(f) WITHIN GROUP (ORDER BY x)` (actual value).
- Correlation/regression family: `CORR`, `COVAR_POP/SAMP`,
  `REGR_SLOPE/INTERCEPT/R2/COUNT/AVG...` — NULL pairs skipped.
- `LISTAGG(col [, sep]) WITHIN GROUP (ORDER BY ...) [ON OVERFLOW TRUNCATE
  '...' WITH|WITHOUT COUNT]` — 11.2+, overflow clause 12.2+. Without the
  clause, exceeding `VARCHAR2` limit raises ORA-01489. `DISTINCT` inside
  `LISTAGG` is 19c+ (*verify*); earlier, dedupe in a subquery.
- `XMLAGG(xmlelement ORDER BY ...)` for XML aggregation (section 8);
  `COLLECT(col)` builds a nested table (needs `CAST(... AS type)`).
- `FIRST/LAST` aggregate: `MAX(x) KEEP (DENSE_RANK FIRST ORDER BY y)` —
  value of `x` for rows ranked first by `y`; also `... LAST`.
- Hypothetical-set: `RANK(v) WITHIN GROUP (ORDER BY col)`,
  `PERCENT_RANK/CUME_DIST/DENSE_RANK` hypothetical forms.
- `GROUP BY ROLLUP(a, b)`, `CUBE(a, b)`, `GROUPING SETS ((a), (b), ())`,
  composite columns, `GROUPING(col)` / `GROUPING_ID(a, b)` to distinguish
  super-aggregate NULLs from data NULLs. `HAVING` filters after grouping;
  pushing row filters to `WHERE` is cheaper and clearer.
- Approximate aggregates (section 12): `APPROX_COUNT_DISTINCT` (12c+),
  `APPROX_MEDIAN/PERCENTILE/SUM/AVG` (later floors, *verify*),
  `APPROX_COUNT/APPROX_RANK` top-k (18c+, *verify*). Error bounds are
  data-dependent; never use for billing/audit counts.

### Analytic (window) functions

Shape: `fn(args) OVER (PARTITION BY ... ORDER BY ... frame)`.

- Ranking: `ROW_NUMBER()` (unique, arbitrary among ties unless `ORDER BY`
  is total), `RANK()` (gaps), `DENSE_RANK()` (no gaps), `PERCENT_RANK()`,
  `CUME_DIST()`, `NTILE(n)`.
- Offset: `LAG/LEAD(col [, offset [, default]]) [IGNORE|RESPECT NULLS]`,
  `FIRST_VALUE/LAST_VALUE(col) [IGNORE NULLS]`, `NTH_VALUE(col, n)
  [FROM FIRST|LAST] [IGNORE NULLS]` (11g+).
- Distribution: `RATIO_TO_REPORT(col) OVER (...)`.
- Window aggregates: `SUM/COUNT/AVG/MIN/MAX(...) OVER (...)` with frame:
  `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`,
  `RANGE BETWEEN INTERVAL '7' DAY PRECEDING AND CURRENT ROW` (logical
  offset, single numeric/date order key), `GROUPS`/`EXCLUDE` clauses —
  floor *verify* per release.
- **Default frame trap**: with `ORDER BY` and no frame, default is
  `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which includes all
  peers of the current row — running totals jump by peer groups. State
  `ROWS` explicitly for row-by-row running totals. `LAST_VALUE` without a
  frame returns the current row's peer value, not the partition's last —
  the classic bug; use `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED
  FOLLOWING`.
- Analytic functions cannot be filtered in the same `WHERE`; wrap in a
  subquery/CTE and filter outside. They are evaluated after `GROUP BY`/
  `HAVING`, so they can window over aggregates.
- Top-N per group pattern: `ROW_NUMBER() OVER (PARTITION BY k ORDER BY
  ...)` in subquery, `WHERE rn <= n` outside. Deterministic tie-breakers
  required for stable results/pagination. For plain top-N use
  `FETCH FIRST n ROWS ONLY / WITH TIES`, `OFFSET ... FETCH` (12c+);
  pre-12c use analytic/`ROWNUM` with ordered subquery (`ROWNUM` is
  assigned before `ORDER BY` in the same query block).

```sql
SELECT dept, emp, salary,
       SUM(salary) OVER (PARTITION BY dept ORDER BY hire_date, emp
                         ROWS BETWEEN UNBOUNDED PRECEDING
                                  AND CURRENT ROW) AS running_total,
       LAG(salary) OVER (PARTITION BY dept ORDER BY hire_date, emp)
         AS prev_salary
FROM employees;
```

## 6. Hierarchical queries and recursive WITH

### CONNECT BY (Oracle classic)

```sql
SELECT LEVEL, emp, mgr, SYS_CONNECT_BY_PATH(emp, '/') AS path,
       CONNECT_BY_ROOT emp AS root_emp, CONNECT_BY_ISLEAF AS is_leaf
FROM employees
START WITH mgr IS NULL
CONNECT BY PRIOR emp = mgr
ORDER SIBLINGS BY emp;
```

- `START WITH` picks roots; `CONNECT BY PRIOR parent_key = child_key`
  walks down (swap sides to walk up). `LEVEL` starts at 1.
- `CONNECT_BY_ROOT col`, `SYS_CONNECT_BY_PATH(col, sep)`,
  `CONNECT_BY_ISLEAF`, `CONNECT_BY_ISCYCLE` (with `NOCYCLE`).
- Cycles raise ORA-01436 unless `NOCYCLE` is specified; then
  `CONNECT_BY_ISCYCLE` flags the looping row.
- `ORDER SIBLINGS BY` preserves hierarchy while sorting siblings; plain
  `ORDER BY` destroys the tree order. `WHERE` filters rows after the walk
  (does not prune subtrees); put pruning conditions in `CONNECT BY`.
- Caveat: `CONNECT BY` without `START WITH` starts from every row —
  accidental Cartesian explosion on large tables.

### Recursive WITH (11.2+, SQL standard)

```sql
WITH tree (emp, mgr, lvl, path) AS (
  SELECT emp, mgr, 1, '/' || emp FROM employees WHERE mgr IS NULL
  UNION ALL
  SELECT e.emp, e.mgr, t.lvl + 1, t.path || '/' || e.emp
  FROM employees e JOIN tree t ON e.mgr = t.emp
)
SEARCH DEPTH FIRST BY emp SET order_col
CYCLE emp SET is_cycle TO 'Y' DEFAULT 'N'
SELECT * FROM tree ORDER BY order_col;
```

- Anchor member `UNION ALL` recursive member; column types/lengths are
  fixed by the anchor — cast path columns wide enough (`CAST(... AS
  VARCHAR2(4000))`) or truncation/ORA-12899 follows.
- `SEARCH DEPTH|BREADTH FIRST BY ... SET col` gives traversal order;
  `CYCLE col SET flag TO ... DEFAULT ...` stops loops (11.2+).
- Recursive member restrictions: no aggregates/`DISTINCT`/`GROUP BY` on
  the recursive reference, recursive table referenced once, no outer join
  to it in most forms — check the SQL reference for your release.
- Prefer recursive `WITH` for portability and cycle/search control;
  `CONNECT BY` remains shorter for simple trees and has `PRIOR` in
  expressions. Graph traversal beyond trees: consider SQL/PGQ property
  graphs (23ai) or Spatial network models — out of scope here.

## 7. JSON in SQL/PL/SQL

Floors: SQL JSON functions 12.1.0.2+ (stored as `VARCHAR2/CLOB/BLOB` with
`IS JSON` check constraint); constructors 12.2+; native `JSON` data type
21c+ (binary OSON storage, faster path access); duality views 23ai
(section 13). Pre-21c, JSON text must be well-formed or functions raise/
return per `ON ERROR` clause; always add `CHECK (col IS JSON)` (or
`IS JSON (STRICT)` where supported) on text storage.

- `JSON_VALUE(doc, path [RETURNING type] [ON EMPTY ...] [ON ERROR ...])`
  — scalar extraction. Path syntax: `$.a.b`, `$.arr[0]`, `$."odd key"`,
  wildcards `$.arr[*]`, filters `$.items[?(@.price > 10)]` (support grows
  by release). `RETURNING NUMBER/DATE/TIMESTAMP/VARCHAR2(n)` controls type;
  default `VARCHAR2(4000)` truncation risk on long strings.
- `JSON_QUERY(doc, path [RETURNING type] [WITH|WITHOUT WRAPPER]
  [ON EMPTY/ERROR ...])` — object/array fragment; `WITH CONDITIONAL
  WRAPPER` for scalar-or-array ambiguity.
- `JSON_EXISTS(doc, path [PASSING bind AS var] [ON ERROR ...])` —
  predicate for `WHERE`; pass binds, never concatenate values into paths.
- `JSON_TABLE(doc, path COLUMNS (col type PATH '...', NESTED PATH '...'
  COLUMNS (...)))` — shred to rows/columns; `FOR ORDINALITY` column gives
  array position. The workhorse for joining JSON to relational data.
- Constructors (12.2+): `JSON_OBJECT(KEY 'k' VALUE v, ... [RETURNING
  type] [ABSENT|NULL ON NULL])`, `JSON_ARRAY(v, ...)`,
  `JSON_OBJECTAGG(k VALUE v)`, `JSON_ARRAYAGG(v ORDER BY ...)` aggregates.
  `ABSENT ON NULL` vs `NULL ON NULL` changes shape — choose deliberately
  and consistently for consumers.
- `JSON_SERIALIZE(doc [RETURNING type])` (12.2+, *verify*),
  `JSON_EQUAL(a, b)` (18c+, *verify*), `JSON_MERGEPATCH(doc, patch)`
  (19c+, *verify*), `JSON_TRANSFORM(doc, SET/APPEND/REMOVE ...)` (21c+,
  *verify*) for in-place style updates returning a new document.
- Indexing: function-based index on `JSON_VALUE(...)` for known paths;
  JSON search index (`CREATE SEARCH INDEX ... FOR JSON`) for ad-hoc paths;
  data guide (`DBMS_JSON` / `JSON_DATAGUIDE`) to discover structure.
  Native `JSON` type (21c+) improves path performance and storage.
- PL/SQL: `JSON_ELEMENT_T`, `JSON_OBJECT_T`, `JSON_ARRAY_T` object types
  (12.2+) for procedural manipulation; `JSON_TABLE` usually beats manual
  parsing. `UTL_JSON` does not exist — do not invent it; APEX_JSON is an
  APEX API, not core PL/SQL.
- Caveats: numbers are IEEE-ish in JSON vs exact `NUMBER` — money in JSON
  needs string or scaled-integer convention; duplicate keys: last wins in
  most Oracle handling, strict mode rejects; path case sensitivity is
  exact; `ON ERROR` defaults differ per function — state them.

```sql
SELECT jt.sku, jt.qty
FROM orders o,
     JSON_TABLE(o.doc, '$.items[*]'
       COLUMNS (sku VARCHAR2(30) PATH '$.sku',
                qty NUMBER       PATH '$.qty')) jt
WHERE JSON_EXISTS(o.doc, '$.items[?(@.qty > 100)]');
```

## 8. XML in SQL/PL/SQL (XML DB)

- `XMLType` storage: binary XML (default, schema-aware or not), CLOB
  (legacy), object-relational (schema-based). Binary XML generally gives
  best query/update performance without schema rigidity.
- Generation: `XMLELEMENT(name, [XMLATTRIBUTES(...)], content...)`,
  `XMLFOREST(val AS name, ...)`, `XMLAGG(element ORDER BY ...)`,
  `XMLROOT(xml, VERSION '1.0' [STANDALONE YES])`,
  `XMLCONCAT(a, b)`, `XMLPI`, `XMLCOMMENT`, `XMLCDATA`.
- Query: `XMLTABLE(xpath PASSING doc COLUMNS col type PATH '...')` —
  shredding, analogous to `JSON_TABLE`; `XMLQUERY(xquery PASSING ...
  RETURNING CONTENT)`, `XMLCAST(xmlquery AS type)`,
  `XMLEXISTS(xpath PASSING doc)` predicate.
- Deprecated/legacy: `EXTRACT`, `EXTRACTVALUE`, `EXISTSNODE` — still seen
  in old code; migrate to `XMLTABLE/XMLQUERY/XMLEXISTS` (namespace
  handling and performance differ).
- `XMLSERIALIZE(CONTENT|DOCUMENT xml AS CLOB|VARCHAR2 [INDENT])`,
  `XMLPARSE(CONTENT|DOCUMENT text [WELLFORMED])`,
  `XMLISVALID`, schema registration via `DBMS_XMLSCHEMA`.
- Namespaces are the usual failure: declare them in `XMLTABLE`/
  `XMLQUERY` (`XMLNAMESPACES`) and match prefixes to URIs, not to the
  document's literal prefixes.
- PL/SQL DOM: `DBMS_XMLDOM`, `DBMS_XMLPARSER`, `DBMS_XMLGEN` (query→XML),
  `DBMS_XMLSAVE` (XML→table DML) — powerful but older APIs; prefer SQL
  XML functions for set-based work.
- Caveat: XML functions on unindexed CLOB columns are full-scan CPU;
  use binary XML + XMLIndex or shred hot paths into columns.

```sql
SELECT x.sku, x.qty
FROM docs d,
     XMLTABLE('/order/item' PASSING d.doc
       COLUMNS sku VARCHAR2(30) PATH '@sku',
               qty NUMBER       PATH 'qty') x;
```

## 9. PL/SQL collections

Three kinds: **associative arrays** (`TABLE OF t INDEX BY PLS_INTEGER|
BINARY_INTEGER|VARCHAR2(n)` — PL/SQL only, sparse, unbounded),
**nested tables** (`TABLE OF t` — SQL type possible, sparse after
`DELETE`, multiset operations), **VARRAYs** (`VARRAY(n) OF t` — bounded,
dense, order preserved, SQL type possible).

- Methods: `COUNT`, `EXISTS(i)`, `FIRST`, `LAST`, `NEXT(i)`, `PRIOR(i)`,
  `EXTEND[(n [, i])]`, `TRIM[(n)]`, `DELETE[(i | i, j)]`, `LIMIT`
  (VARRAY bound, else `NULL`).
- Initialisation: nested table/VARRAY variables start `NULL` (atomically
  null) until constructor `t()` / `t(1,2,3)`; touching a null collection
  raises `COLLECTION_IS_NULL` (ORA-06531). Associative arrays start empty.
- Iteration over sparse collections: `i := c.FIRST; WHILE i IS NOT NULL
  LOOP ... i := c.NEXT(i); END LOOP;` — never `FOR i IN 1..c.COUNT` on
  sparse data. `EXISTS` before reading an index that may be missing
  (`NO_DATA_FOUND` otherwise).
- SQL interaction: `TABLE(collection)` in `FROM` (needs SQL-level type, or
  `CAST`); `COLLECT` aggregate into nested table; `MEMBER OF`,
  `SUBMULTISET OF`, `MULTISET UNION/INTERSECT/EXCEPT [DISTINCT]`,
  `CARDINALITY(c)`, `SET(c)` dedupe, `IS A SET`, `IS EMPTY`.
- Records: `%ROWTYPE`, explicit `TYPE r IS RECORD (...)`, `TYPE t IS TABLE
  OF r` for bulk row handling. Qualified expressions (18c+) ease record/
  collection construction: `r := rec_t(a => 1, b => 2)` style — *verify*
  syntax per type.
- Exceptions: `SUBSCRIPT_BEYOND_COUNT` (ORA-06533), `SUBSCRIPT_OUTSIDE_
  LIMIT` (ORA-06532), `ACCESS_INTO_NULL` (ORA-06530) for object attributes.
- Performance: associative arrays of records are the standard in-memory
  cache; `PLS_INTEGER` index is fastest. Huge collections live in PGA —
  watch `PGA_AGGREGATE_LIMIT`; stream with `BULK COLLECT ... LIMIT n`
  (section 11) instead of loading unbounded result sets.

```sql
DECLARE
  TYPE t_map IS TABLE OF NUMBER INDEX BY VARCHAR2(30);
  m t_map; k VARCHAR2(30);
BEGIN
  m('alpha') := 1; m('beta') := 2;
  k := m.FIRST;
  WHILE k IS NOT NULL LOOP
    DBMS_OUTPUT.PUT_LINE(k || '=' || m(k));
    k := m.NEXT(k);
  END LOOP;
END;
```

## 10. Cursors, exceptions, error handling

### Cursors

- Implicit cursor: `SQL%ROWCOUNT`, `SQL%FOUND`, `SQL%NOTFOUND`,
  `SQL%ISOPEN` (always false after implicit statement). After `SELECT ...
  INTO`, `SQL%ROWCOUNT` is 1 on success. Caveat: reading `SQL%ROWCOUNT`
  after an intervening statement (even `DBMS_OUTPUT`) reads the wrong
  statement — capture immediately.
- Explicit cursor: `CURSOR c(p NUMBER) IS SELECT ...; OPEN c(1); FETCH c
  INTO r; ... CLOSE c;` Attributes `c%FOUND/%NOTFOUND/%ROWCOUNT/%ISOPEN`.
  Cursor `FOR r IN c(1) LOOP` opens/fetches/closes implicitly — prefer it.
  `FOR r IN (SELECT ...) LOOP` inline form for one-off queries.
- `SELECT ... INTO` raises `NO_DATA_FOUND` (zero rows) and
  `TOO_MANY_ROWS` (more than one) — by design; use explicit cursor or
  aggregate (`MAX`) when zero/many is legitimate, and say so in a comment.
- REF CURSOR: `SYS_REFCURSOR` (weak) or `TYPE t IS REF CURSOR RETURN
  rowtype` (strong). `OPEN rc FOR SELECT ... USING bind;` also dynamic
  SQL. Returning ref cursors to clients: define column contract; client
  must close. Cursor expressions `CURSOR(SELECT ...)` as column values
  are niche — prefer joins/`JSON_TABLE`.
- `SELECT ... FOR UPDATE [OF col] [NOWAIT | WAIT n | SKIP LOCKED]` —
  row locking; `SKIP LOCKED` (11g+) for queue patterns. `WHERE CURRENT OF
  cursor` updates the fetched row (same session/transaction). Lock order
  discipline prevents deadlocks (ORA-00060); keep transactions short.
- `BULK COLLECT INTO` with `LIMIT` for batch fetching (section 11).
  Fetching row-by-row across PL/SQL↔SQL boundary is the classic slow
  pattern; bulk or pure SQL first.

### Exceptions

- Predefined: `NO_DATA_FOUND` (-1403), `TOO_MANY_ROWS` (-1422),
  `DUP_VAL_ON_INDEX` (-1), `VALUE_ERROR` (-6502), `ZERO_DIVIDE` (-1476),
  `INVALID_NUMBER` (-1722), `CURSOR_ALREADY_OPEN` (-6511),
  `INVALID_CURSOR` (-1001), `ACCESS_INTO_NULL` (-6530),
  `COLLECTION_IS_NULL` (-6531), `SUBSCRIPT_OUTSIDE_LIMIT` (-6532),
  `SUBSCRIPT_BEYOND_COUNT` (-6533), `CASE_NOT_FOUND` (-6592),
  `ROWTYPE_MISMATCH` (-6504), `SELF_IS_NULL` (-30625),
  `LOGIN_DENIED` (-1017), `NOT_LOGGED_ON` (-1012),
  `PROGRAM_ERROR` (-6501), `STORAGE_ERROR` (-6500),
  `TIMEOUT_ON_RESOURCE` (-51).
- User-defined: `e EXCEPTION; PRAGMA EXCEPTION_INIT(e, -20001);` maps an
  ORA code to a name; `RAISE e;` / `RAISE_APPLICATION_ERROR(-20000..-20999,
  msg [, keep_errors])` for application errors. Message length limit
  ~2048 bytes; include identifiers, not secrets/PII.
- `SQLCODE` / `SQLERRM[(code)]` — only meaningful inside a handler;
  `SQLERRM` truncates at 512 bytes in some contexts. Prefer
  `DBMS_UTILITY.FORMAT_ERROR_STACK` (full stack text) and
  `DBMS_UTILITY.FORMAT_ERROR_BACKTRACE` (line where error originated,
  10g+) captured **in the handler** before any other statement.
- `WHEN OTHERS THEN` must re-raise (`RAISE;`) or convert deliberately;
  swallowing `WHEN OTHERS THEN NULL` hides corruption. Log via autonomous
  transaction (section 11) then re-raise.
- Propagation: unhandled exception rolls back the failing statement (not
  the whole transaction, unless the client/session ends); PL/SQL block
  exit with exception leaves transaction state to the caller — document
  who commits/rolls back.
- `EXCEPTION` in a function used from SQL: unhandled errors surface as
  ORA-06512 stack wrapping the root ORA code — clients should parse the
  root code, and designers should avoid exceptions for normal control flow
  in SQL-called functions (also purity/parallel restrictions).

```sql
BEGIN
  do_work;
EXCEPTION
  WHEN DUP_VAL_ON_INDEX THEN
    log_error(SQLCODE, DBMS_UTILITY.FORMAT_ERROR_BACKTRACE);
    RAISE;
END;
```

## 11. Dynamic SQL, bulk processing, transactions, DML patterns

### Dynamic SQL — safely

- `EXECUTE IMMEDIATE stmt [INTO ...] [USING [IN|OUT|IN OUT] bind, ...]
  [RETURNING INTO ...]` — native dynamic SQL for known bind/column shape.
  DDL via `EXECUTE IMMEDIATE` commits implicitly before/after — never in
  the middle of a transaction expecting atomicity.
- `DBMS_SQL` package when columns/binds are unknown until runtime:
  `OPEN_CURSOR, PARSE, BIND_VARIABLE, DEFINE_COLUMN, EXECUTE,
  FETCH_ROWS, COLUMN_VALUE, CLOSE_CURSOR`; `DESCRIBE_COLUMNS` for shape
  discovery; `TO_REFCURSOR`/`TO_CURSOR_NUMBER` conversions (11g+).
  Always close cursors in exception paths.
- **Injection rules**: values always as binds (`USING`), never string
  concatenation. Identifiers (table/column names) cannot be binds —
  validate with `DBMS_ASSERT.SIMPLE_SQL_NAME`, `SCHEMA_NAME`,
  `SQL_OBJECT_NAME`, `ENQUOTE_NAME`, `ENQUOTE_LITERAL` (last resort for
  literals), or whitelist against a fixed list/`ALL_OBJECTS` lookup.
  Sorting direction, `IN`-list length and optional predicates are the
  usual injection holes — build placeholders, bind values.
- Bind vs literal: literals defeat cursor sharing (hard parses, library
  cache pressure) and invite injection; binds can cause plan instability
  with skewed data (bind peeking/adaptive cursor sharing) — the fix is
  statistics/histograms or SQL plan management, not literal concatenation.
- `OPEN rc FOR dynamic_stmt USING ...` returns dynamic result sets.
  Bulk dynamic: `EXECUTE IMMEDIATE ... FORALL`? No — use `FORALL` with a
  static statement, or `DBMS_SQL` array binds (`BIND_ARRAY`).

```sql
EXECUTE IMMEDIATE
  'UPDATE ' || DBMS_ASSERT.SIMPLE_SQL_NAME(p_table) ||
  ' SET status = :1 WHERE id = :2'
  USING p_status, p_id;
```

### Bulk processing

- `SELECT ... BULK COLLECT INTO coll [LIMIT n]`; `FETCH c BULK COLLECT
  INTO coll LIMIT n` in a loop, exit when `coll.COUNT = 0` after
  processing (check count, not `%NOTFOUND` alone, with `LIMIT`).
- `FORALL i IN 1..coll.COUNT [SAVE EXCEPTIONS] DML ... coll(i) ...` —
  one SQL execution for the batch. Sparse collections:
  `FORALL i IN INDICES OF coll [BETWEEN a AND b]`, `VALUES OF` (11g+).
- `SQL%BULK_ROWCOUNT(i)` per-row affected counts; with `SAVE EXCEPTIONS`,
  failures collect in `SQL%BULK_EXCEPTIONS` (`ERROR_INDEX`, `ERROR_CODE`)
  and raise ORA-24381 at end — inspect and report per-row outcomes.
- `RETURNING col BULK COLLECT INTO coll` combines DML + capture.
- Batch sizing: `LIMIT 100..1000` typical; commit per batch only when
  restartability design allows it (idempotent keys, progress marker) —
  otherwise one transaction. `FORALL` with huge collections pressures PGA.

### Transactions and locking

- `COMMIT [WORK]`, `ROLLBACK [WORK] [TO savepoint]`, `SAVEPOINT name`.
  Savepoints allow partial rollback; reusing a name moves the savepoint.
- `PRAGMA AUTONOMOUS_TRANSACTION` — independent transaction in a
  procedure/function/trigger/block; must `COMMIT`/`ROLLBACK` before return
  or ORA-06519. Standard for error logging that survives caller rollback.
  Caveats: autonomous code cannot see caller's uncommitted changes;
  deadlock risk if it touches rows the caller has locked; sequences are
  not transactional anyway.
- `SET TRANSACTION ISOLATION LEVEL SERIALIZABLE | READ COMMITTED`,
  `SET TRANSACTION READ ONLY` — must be first statement of transaction.
  Serializable raises ORA-08177 on write conflicts — design retry.
- `LOCK TABLE t IN EXCLUSIVE|SHARE|ROW EXCLUSIVE MODE [NOWAIT]` — rarely
  right in OLTP; prefer row locks. DDL takes dictionary locks and commits.
- Statement-level atomicity: a failing DML rolls back itself, including
  trigger effects, but not prior statements. `LOG ERRORS INTO errtab
  [REJECT LIMIT n]` (DML error logging, 10g+) captures row failures
  instead of aborting — create log table with `DBMS_ERRLOG.CREATE_ERROR_LOG`.

### RETURNING, MERGE, PIVOT

- `INSERT/UPDATE/DELETE ... RETURNING expr INTO var` — single row;
  `... RETURNING expr BULK COLLECT INTO coll` — many rows. 23ai:
  `RETURNING OLD.col AS ..., NEW.col AS ...` for before/after values
  (*verify* exact syntax). Avoids re-select races.
- `MERGE INTO target USING source ON (join) WHEN MATCHED THEN UPDATE SET
  ... [DELETE WHERE ...] [WHERE ...] WHEN NOT MATCHED THEN INSERT ...
  [WHERE ...]` — upsert in one statement. Caveats: source must not match
  a target row twice (ORA-30926); cannot update columns in the `ON`
  clause; concurrent merges can still hit unique violations — handle
  `DUP_VAL_ON_INDEX` with retry, or serialise. `MERGE` + `RETURNING` is
  not available in older releases (*verify* 23ai).
- `PIVOT (agg(col) FOR pivot_col IN (v1 AS a, v2 AS b))` (11g+) — values
  must be listed literally (dynamic pivot needs dynamic SQL or
  `PIVOT XML` with `IN (SELECT ...)`/`ANY`). `UNPIVOT [INCLUDE NULLS]
  (val FOR name IN (col1, col2))` — default excludes NULLs, silently
  dropping rows; state `INCLUDE NULLS` when completeness matters.

```sql
MERGE INTO stock s
USING (SELECT :sku AS sku, :qty AS qty FROM dual) src
ON (s.sku = src.sku)
WHEN MATCHED THEN UPDATE SET s.qty = s.qty + src.qty
WHEN NOT MATCHED THEN INSERT (sku, qty) VALUES (src.sku, src.qty);
```

## 12. Approximate functions and MATCH_RECOGNIZE

- `APPROX_COUNT_DISTINCT(col)` (12c+) — HyperLogLog estimate, typically
  within a few percent; huge saving on big distinct counts.
- `APPROX_MEDIAN(col)`, `APPROX_PERCENTILE(f) WITHIN GROUP (...)`,
  `APPROX_SUM/AVG` — floors in 12.2–19c range, *verify* per release.
  `APPROX_COUNT(col, n)`, `APPROX_RANK(...)` approximate top-k with
  `APPROXIMATE` clause on `FETCH FIRST` (18c+, *verify*).
- Rules: dashboards/trends yes; reconciliation, billing, legal counts no.
  Document approximation in report footnotes; results can differ slightly
  between executions/plans.
- `MATCH_RECOGNIZE` (12c+) — row pattern recognition (sessionisation,
  funnel steps, fraud sequences) in SQL:

```sql
SELECT *
FROM events
MATCH_RECOGNIZE (
  PARTITION BY user_id ORDER BY ts
  MEASURES FIRST(login.ts) AS start_ts, LAST(click.ts) AS end_ts,
           CLASSIFIER() AS last_step
  ONE ROW PER MATCH
  AFTER MATCH SKIP TO NEXT ROW
  PATTERN (login click+ purchase?)
  DEFINE click AS click.kind = 'click',
         purchase AS purchase.kind = 'buy'
);
```

  Key parts: `PARTITION BY/ORDER BY` stream, `PATTERN` regex over row
  variables, `DEFINE` predicates (can reference `PREV/NEXT/FIRST/LAST`
  and aggregates with `RUNNING|FINAL`), `MEASURES` output expressions,
  `ONE ROW PER MATCH | ALL ROWS PER MATCH [SHOW EMPTY MATCHES]`,
  `AFTER MATCH SKIP PAST LAST ROW | TO NEXT ROW | TO FIRST|LAST var`.
  Caveats: greedy quantifiers and backtracking cost on long partitions;
  test pattern selectivity; ordering must be total (add tie-breaker).

## 13. 23ai notes: SQL BOOLEAN and duality views

- **SQL `BOOLEAN` type (23ai)**: columns, expressions and PL/SQL share a
  real boolean. Literals `TRUE`, `FALSE`; unknown is `NULL`. Predicates
  `IS TRUE / IS FALSE / IS UNKNOWN`, `IS NOT TRUE` etc. Functions can
  return boolean to SQL. Pre-23ai estates emulate with `NUMBER(1)` +
  `CHECK (col IN (0,1))` or `CHAR(1) 'Y'/'N'` — migration must decide
  NULL/unknown mapping explicitly; client drivers need versions that map
  the type. Aggregation `COUNT`/`SUM` over boolean: cast deliberately.
  Boolean in `GROUP BY`/`DISTINCT`/indexes behaves per 23ai book — *verify*
  before designing keys on it.
- **JSON Relational Duality Views (23ai)**: a view exposing relational
  tables as JSON documents (and vice versa) with insert/update/delete
  through either representation, optimistic concurrency via document
  `ETag`-style metadata. Design notes: root table + nested child arrays,
  field mapping/renaming, read-only vs updatable fields; concurrency
  conflicts surface as errors clients must retry. Only available 23ai+;
  pre-23ai alternative is `JSON_TABLE` shredding + `JSON_OBJECT`
  construction with hand-written DML. Confirm licensing/edition and
  driver support in the 23ai JSON guide before committing an API to it.
- Other 23ai items to check in the release book before use: `RETURNING
  OLD/NEW`, `IF EXISTS/IF NOT EXISTS` DDL guards, vector data type and
  similarity search, `DBMS_*` additions. None of these backport to 19c —
  guard code paths by version in mixed estates.

## 14. Built-in packages — session, diagnostics, security

General rules for all `DBMS_*`/`UTL_*` packages: availability and
privileges vary by edition/release; definer-rights units need **direct**
grants (roles do not apply inside named PL/SQL); many packages are
`EXECUTE`-granted to `PUBLIC` by default in some releases and revoked in
hardened installs — check `ALL_TAB_PRIVS` on the target. Signatures below
are sketches; the Packages and Types Reference (`arpls/`) is authoritative.

### DBMS_OUTPUT

- `ENABLE(buffer_size)` (`NULL` = unlimited, 10g+), `DISABLE`,
  `PUT_LINE(text)`, `PUT(text)`, `NEW_LINE`, `GET_LINE(line, status)`,
  `GET_LINES(lines, numlines)`.
- Caveats: output is buffered until block end — useless for progress
  monitoring of long jobs and invisible to other sessions. Line length
  limit 32767 bytes (ORA-20000/ORU-10028 family when exceeded/disabled
  buffer full). Never use as an application logging mechanism; use a log
  table + autonomous transaction, or `DBMS_APPLICATION_INFO` (below).
  In SQLcl/SQL*Plus: `SET SERVEROUTPUT ON`.

### DBMS_UTILITY

- `FORMAT_ERROR_STACK RETURN VARCHAR2` — full error stack text.
  `FORMAT_ERROR_BACKTRACE RETURN VARCHAR2` — where the error originated
  (10g+). `FORMAT_CALL_STACK` — current call stack (debugging; parsing it
  in production code is fragile).
- `GET_TIME RETURN NUMBER` — centiseconds since an epoch (wraps);
  `GET_CPU_TIME` — CPU centiseconds. For elapsed timing prefer
  `SYSTIMESTAMP` differences or `DBMS_UTILITY.GET_TIME` deltas within one
  run; handle wraparound.
- `COMMA_TO_TABLE(list, tablen OUT, tab OUT)` / `TABLE_TO_COMMA` — legacy
  comma-list splitting (names only, restrictive); prefer `JSON_TABLE`,
  `REGEXP` or collection binds.
- `NAME_RESOLVE(name, context, schema OUT, part1 OUT, ...)` — resolve an
  object name as the compiler would; `NAME_TOKENIZE` splits qualified
  names. Useful in code generators.
- `EXPAND_SQL_TEXT(input_sql, output_sql OUT)` (12.2+) — expands views/
  synonyms into underlying SQL text; diagnostic aid, output not guaranteed
  executable verbatim.
- `HASH(base, hash_size, raw?)` — legacy hash; not cryptographic.
  `IS_CLUSTER_DATABASE`, `PORT_STRING`, `DB_VERSION(version OUT, compat
  OUT)` — environment probes; prefer `V$INSTANCE`/`PRODUCT_COMPONENT_VERSION`
  views when privileged.
- `ANALYZE_SCHEMA/DATABASE` — legacy statistics; use `DBMS_STATS`.

### DBMS_APPLICATION_INFO

- `SET_MODULE(module_name, action_name)`, `SET_ACTION(action_name)`,
  `SET_CLIENT_INFO(info)`, `READ_MODULE(module OUT, action OUT)`,
  `READ_CLIENT_INFO(info OUT)`.
- Visible in `V$SESSION.MODULE/ACTION/CLIENT_INFO`, AWR/ASH — the cheapest
  observability win: set module at entry, action per phase, clear at exit
  (including exception paths). Length limits (module 48, action 32,
  client_info 64 chars) — truncate deliberately.
- `SET_SESSION_LONGOPS(rindex IN OUT, slno IN OUT, op_name, target,
  context, sofar, totalwork, units)` — progress in `V$SESSION_LONGOPS`
  for long batch steps; first call with `rindex` from
  `SET_SESSION_LONGOPS_NOHINT` pattern per docs.

### DBMS_ASSERT

- `SIMPLE_SQL_NAME(name)`, `QUALIFIED_SQL_NAME(name)`, `SCHEMA_NAME(name)`,
  `SQL_OBJECT_NAME(name)`, `ENQUOTE_NAME(name [, capitalize])`,
  `ENQUOTE_LITERAL(text)`, `NOOP(text)`.
- Each returns the validated/quoted value or raises ORA-44002..44004
  family. Use for every identifier interpolated into dynamic SQL
  (section 11). `ENQUOTE_LITERAL` is a last resort — binds are better.
  Note: validation is syntactic; it does not check authorisation — pair
  with whitelist/privilege checks for user-supplied object names.

### DBMS_LOCK

- `ALLOCATE_UNIQUE(lockname, lockhandle OUT [, expiration_secs])`,
  `REQUEST(lockhandle|id, lockmode, timeout, release_on_commit) RETURN
  NUMBER` (0 = success, 1 = timeout, 2 = deadlock, 3 = parameter error,
  4 = already own, 5 = illegal handle), `RELEASE(handle) RETURN NUMBER`,
  `CONVERT(handle, lockmode, timeout)`.
- Lock modes: 1 null, 2 row-share, 3 row-exclusive, 4 share, 5
  share-row-exclusive, 6 exclusive (mirroring table lock modes).
- `SLEEP(seconds)` — pauses session; exists in `DBMS_LOCK` in older
  releases, `DBMS_SESSION.SLEEP` added 18c. Sleeping in production code
  usually signals a polling design to revisit; never sleep holding locks.
- User locks coordinate application-level critical sections across
  sessions (e.g. single-runner batch). Caveats: handle allocation commits
  implicitly in some paths (check docs); locks release on session end;
  `release_on_commit=TRUE` ties lifetime to transaction. Requires
  `EXECUTE` grant (not always PUBLIC).

### DBMS_SESSION

- `SET_IDENTIFIER(client_id)` / `CLEAR_IDENTIFIER` — `CLIENT_IDENTIFIER`
  in `V$SESSION`, used by VPD/auditing; set from authenticated identity,
  never from unverified input.
- `SET_CONTEXT(namespace, attribute, value [, username, client_id])`,
  `CLEAR_CONTEXT`, `SYS_CONTEXT(namespace, attribute)` (SQL function) —
  application contexts; `USERENV` namespace gives `SESSION_USER`,
  `CURRENT_SCHEMA`, `IP_ADDRESS`, `SID`, `INSTANCE`, `DB_NAME`,
  `SERVICE_NAME`, `CON_ID` (12c multitenant) etc.
- `IS_ROLE_ENABLED(role) RETURN BOOLEAN`, `UNIQUE_SESSION_ID`,
  `MODIFY_PACKAGE_STATE(flag)` / `RESET_PACKAGE` — package state control
  (connection-pool hygiene); `SET_NLS(param, value)`,
  `SET_SQL_TRACE(boolean)` (legacy; prefer `DBMS_MONITOR`/SQL trace
  events), `SLEEP(seconds)` (18c+), `FREE_UNUSED_USER_MEMORY`.
- Caveat: `ALTER SESSION` via dynamic SQL inside PL/SQL affects the
  caller's session — document side effects; prefer `SET_NLS` wrappers
  where they exist.

### DBMS_SCHEDULER

- Objects: programs (`CREATE_PROGRAM`), schedules (`CREATE_SCHEDULE`),
  jobs (`CREATE_JOB`), chains (`CREATE_CHAIN`, `DEFINE_CHAIN_STEP`,
  `DEFINE_CHAIN_RULE`), job classes, windows/window groups, credentials
  (12c+, for external jobs), file watchers.
- `CREATE_JOB(job_name, job_type => 'PLSQL_BLOCK'|'STORED_PROCEDURE'|
  'EXECUTABLE', job_action, start_date, repeat_interval, end_date,
  enabled, auto_drop, comments)`. `repeat_interval` accepts calendaring
  syntax (`FREQ=DAILY;BYHOUR=2;BYMINUTE=0`) or a PL/SQL expression
  returning next date — calendaring syntax is declarative and DST-aware
  with named time zones; expression form is opaque to tooling.
- `ENABLE/DISABLE(name)`, `RUN_JOB(name [, use_current_session])`,
  `STOP_JOB`, `DROP_JOB`, `SET_ATTRIBUTE(name, attribute, value)`,
  `SET_JOB_ARGUMENT_VALUE`, `COPY_JOB`.
- Diagnostics: `ALL_SCHEDULER_JOBS`, `ALL_SCHEDULER_JOB_RUN_DETAILS`
  (status, error#, run duration), `ALL_SCHEDULER_RUNNING_JOBS`.
  `max_run_duration`, `job_priority`, `restartable`, `raise_events`
  attributes matter for production jobs.
- Caveats: replaces `DBMS_JOB` (do not use in new code); jobs run as the
  job owner with definer rights — direct grants required; external
  (`EXECUTABLE`) jobs need credentials and OS hardening, and are a common
  audit finding; scheduler time zone (`DBMS_SCHEDULER.SET_SCHEDULER_
  ATTRIBUTE('default_timezone', ...)`) vs job `start_date` zone confusion
  causes DST drift. In PDBs, jobs are local to the PDB.

### DBMS_STATS

- `GATHER_TABLE_STATS(ownname, tabname [, partname, estimate_percent,
  method_opt, degree, granularity, cascade, no_invalidate, force])`,
  `GATHER_INDEX_STATS`, `GATHER_SCHEMA_STATS`, `GATHER_DATABASE_STATS`,
  `GATHER_DICTIONARY_STATS`, `GATHER_FIXED_OBJECTS_STATS`.
- Defaults: `estimate_percent => DBMS_STATS.AUTO_SAMPLE_SIZE` (11g+,
  near-exact with synopses), `method_opt => 'FOR ALL COLUMNS SIZE AUTO'`
  (histograms where useful), `cascade => TRUE` for indexes.
- `DELETE_TABLE_STATS`, `LOCK_TABLE_STATS/UNLOCK_TABLE_STATS` (freeze
  stats for volatile staging tables), `SET_TABLE_PREFS/GET_PREFS`
  (e.g. `INCREMENTAL` for partitioned tables 11g+, `PUBLISH`, `STALE_
  PERCENT`), `EXPORT/IMPORT_TABLE_STATS` via stat table
  (`CREATE_STAT_TABLE`), `RESTORE_TABLE_STATS(as_of_timestamp)`.
- `CREATE_EXTENDED_STATS(ownname, tabname, extension)` — column groups /
  expression statistics for correlated predicates.
- Caveats: gathering stats invalidates dependent cursors (soft/hard
  reparse storms) — `no_invalidate` and maintenance windows matter;
  concurrent gathering (12c+) needs configuration; statistics on
  expression/function-based indexes need the expression gathered;
  approximate NDV synopses make `AUTO_SAMPLE_SIZE` fast but verify on
  skewed data. Never gather stats as a reflex fix for a bad plan —
  diagnose with `DBMS_XPLAN` first.

### DBMS_XPLAN

- `DISPLAY(table_name, statement_id, format)` — from `PLAN_TABLE` after
  `EXPLAIN PLAN`. `DISPLAY_CURSOR(sql_id, child_number, format)` — actual
  executed plan from cursor cache; `DISPLAY_CURSOR` with `NULL` sql_id =
  last statement in session (SQL*Plus/SQLcl). `DISPLAY_AWR(sql_id)`,
  `DISPLAY_SQL_PLAN_BASELINE`, `DISPLAY_SQLSET`.
- Format options: `BASIC`, `TYPICAL` (default), `ALL`, `ADVANCED`,
  plus modifiers `PREDICATE`, `OUTLINE`, `PEEKED_BINDS`, `NOTE`,
  `ALIAS`, `PROJECTION`, `BYTES`, `COST`, `PARTITION`, `PARALLEL`,
  `IOSTATS`/`MEMSTATS`/`ALLSTATS LAST` (requires `STATISTICS_LEVEL=ALL`
  or `/*+ GATHER_PLAN_STATISTICS */` hint for actual row counts).
- Reading plans: compare estimated vs actual rows (`E-Rows`/`A-Rows`)
  to find cardinality misestimates; check predicate section for access
  vs filter predicates and implicit conversions; `Starts` shows nested
  loop inner executions. `EXPLAIN PLAN` plan can differ from executed
  plan (binds, adaptive features) — prefer `DISPLAY_CURSOR`.
- Privileges: `SELECT` on `V$SQL_PLAN` etc. or `SELECT_CATALOG_ROLE`-type
  access for other sessions' cursors.

### DBMS_CRYPTO

- `ENCRYPT(src, typ, key [, iv])`, `DECRYPT(src, typ, key [, iv])` for
  `RAW/BLOB/CLOB` overloads; `typ` combines algorithm + chaining +
  padding constants (`ENCRYPT_AES256`, `CHAIN_CBC`, `PAD_PKCS5`, ...).
- `HASH(src, typ)` — `HASH_SH1` (legacy), `HASH_SH256/384/512` (check
  floor), `HASH_MD5` (broken, legacy only). `MAC(src, typ, key)` —
  HMAC variants. `RANDOMBYTES(n)` — cryptographically strong random.
- Caveats: key management is your problem — keys in code/tables defeat
  the purpose; use Oracle Wallet/TDE or an external KMS, rotate keys,
  random IV per message (deterministic IV leaks plaintext equality),
  authenticated modes where available or encrypt-then-MAC. Password
  storage: do **not** roll your own with `HASH` — use a vetted password
  hashing scheme at the application tier. Edition/licensing: confirm
  availability on your edition (historically EE-associated; check the
  licensing guide for your release).

### DBMS_RANDOM

- `SEED(val)`, `INITIALIZE(seed)`, `VALUE[(low, high)] RETURN NUMBER`
  ([0,1) or [low,high)), `NORMAL` (Gaussian), `STRING(opt, len)`
  (`'U'|'L'|'A'|'X'|'P'` character classes), `RANDOM` (integer, legacy),
  `TERMINATE`.
- Not cryptographically secure — sampling, test data, jitter only.
  For tokens/keys use `DBMS_CRYPTO.RANDOMBYTES` or `SYS_GUID()`
  (16-byte GUID; uniqueness, not secrecy). Seeding with predictable
  values makes sequences reproducible — a feature for tests, a bug in
  production sampling.

### DBMS_METADATA

- `GET_DDL(object_type, name [, schema, version, model, transform]) RETURN
  CLOB`, `GET_XML(...)`, `GET_DEPENDENT_DDL`, `GET_GRANTED_DDL`.
  Object types: `TABLE`, `INDEX`, `VIEW`, `PROCEDURE`, `PACKAGE`,
  `TRIGGER`, `SEQUENCE`, `SYNONYM`, `TYPE`, `CONSTRAINT` (dependent),
  etc. — full list in the Packages reference.
- Session transform params: `SET_TRANSFORM_PARAM(DBMS_METADATA.SESSION_
  TRANSFORM, 'SQLTERMINATOR', TRUE)`, `'PRETTY'`, `'SEGMENT_ATTRIBUTES'`,
  `'STORAGE'`, `'TABLESPACE'`, `'CONSTRAINTS'`, `'REF_CONSTRAINTS'`,
  `'EMIT_SCHEMA'`. Reset transforms after use in shared sessions.
- Uses: deployment diffs, code review of live objects, migration scripts.
  Caveats: output reflects dictionary state, not source control truth;
  privileges (`SELECT_CATALOG_ROLE`/object owner) gate visibility;
  `GET_DDL` for packages returns spec/body separately (`PACKAGE` vs
  `PACKAGE_BODY`).

### DBMS_REDEFINITION (online table redefinition)

- Flow: `CAN_REDEF_TABLE(uname, tname [, options_flag])` →
  `START_REDEF_TABLE(uname, orig_table, int_table [, col_mapping,
  options_flag])` → `COPY_TABLE_DEPENDENTS(...)` (indexes, triggers,
  constraints, privileges; returns error count) → `SYNC_INTERIM_TABLE`
  (catch up) → `FINISH_REDEF_TABLE` (brief lock, swap) →
  drop interim. `ABORT_REDEF_TABLE` to back out.
- `options_flag`: `CONS_USE_PK` (primary key, preferred) or
  `CONS_USE_ROWID`. Column mapping string allows rename/type change/
  new columns with defaults.
- Uses: move tablespace, change partitioning, convert heap↔IOT,
  add/drop columns online, change column types with minimal downtime.
- Caveats: requires privileges (`EXECUTE` on package, `CREATE ANY TABLE`
  etc. or `DBMS_REDEFINITION` grants per docs); materialized view log
  created on original — space and DML overhead; some object types/
  features unsupported (check restrictions list: e.g. certain LOB,
  ADT, fine-grained auditing cases); test the full cycle including
  dependents and grants on a copy; edition/licensing check.

### DBMS_PARALLEL_EXECUTE

- Pattern: `CREATE_TASK(task_name)` → chunk the work:
  `CREATE_CHUNKS_BY_ROWID(task, schema, table, by_row, chunk_size)`,
  `CREATE_CHUNKS_BY_NUMBER_COL(task, table, col, chunk_size)`, or
  `CREATE_CHUNKS_BY_SQL(task, sql_stmt, by_rowid)`.
- `RUN_TASK(task_name, sql_stmt, language_flag, parallel_level)` — the
  statement uses `:start_id`/`:end_id` binds for chunk bounds; each chunk
  commits independently. `TASK_STATUS`, `RESUME_TASK`, `STOP_TASK`,
  `DROP_TASK`, `DROP_CHUNKS`; progress in `USER_PARALLEL_EXECUTE_TASKS/
  CHUNKS` views.
- Uses: mass updates/deletes, backfills, index-less data fixes with
  restartability. Caveats: chunk statement must be idempotent or
  restart-safe; parallel DML/DDL interactions and undo/redo volume;
  `parallel_level` competes with OLTP — schedule and cap it; errored
  chunks need inspection before `RESUME_TASK`.

## 15. UTL_FILE, UTL_HTTP, UTL_SMTP

### UTL_FILE (server-side files)

- `FOPEN(location, filename, open_mode [, max_linesize] [, charset]) RETURN
  FILE_TYPE` — modes `R W A RB WB AB`; `location` is a `DIRECTORY` object
  name (never a raw path in modern releases). `IS_OPEN`, `FCLOSE`,
  `FCLOSE_ALL`, `FFLUSH`.
- `GET_LINE(file, buffer [, len])` — raises `NO_DATA_FOUND` at EOF;
  `PUT_LINE(file, text [, autoflush])`, `PUT`, `PUTF` (printf-style
  `%s`), `NEW_LINE`, `GET_RAW/PUT_RAW` for binary.
- `FREMOVE(location, filename)`, `FRENAME(src_loc, src, dest_loc, dest
  [, overwrite])`, `FCOPY`, `FGETATTR(location, filename, exists OUT,
  file_length OUT, block_size OUT)`.
- Exceptions: `INVALID_PATH`, `INVALID_MODE`, `INVALID_FILEHANDLE`,
  `INVALID_OPERATION`, `READ_ERROR`, `WRITE_ERROR`, `INTERNAL_ERROR`,
  `CHARSETMISMATCH`, `FILE_OPEN`, `INVALID_MAXLINESIZE`,
  `INVALID_FILENAME`, `ACCESS_DENIED`.
- Caveats: files live on the **database server** (or ASM/ACFS contexts),
  not the client; `DIRECTORY` grants (`READ/WRITE`) are powerful — grant
  narrowly, never `PUBLIC` on broad paths; line size max 32767; character
  set conversion on text mode; no locking protocol — concurrent writers
  corrupt; prefer external tables for bulk file ingest, `UTL_FILE` for
  generated reports/extracts. Filename path traversal (`../`) is blocked
  by directory abstraction — keep it that way, validate filenames anyway.

### UTL_HTTP (HTTP client from PL/SQL)

- Flow: `BEGIN_REQUEST(url [, method, http_version]) RETURN REQ` →
  `SET_HEADER(req, name, value)`, `SET_BODY_CHARSET`, `WRITE_TEXT/
  WRITE_RAW/WRITE_LINE(req, data)` → `GET_RESPONSE(req) RETURN RESP` →
  `resp.status_code`, `GET_HEADER_COUNT/GET_HEADER(resp, i, name OUT,
  value OUT)`, `READ_TEXT/READ_RAW/READ_LINE(resp, buffer)` loop →
  `END_RESPONSE(resp)`. `END_REQUEST` on error paths.
- Configuration: `SET_WALLET(path, password)` for HTTPS client certs/CA,
  `SET_PROXY`, `SET_TRANSFER_TIMEOUT(seconds)`, `SET_PERSISTENT_CONN_
  SUPPORT`, `SET_COOKIE_SUPPORT`, `SET_FOLLOW_REDIRECT`, `SET_AUTHENTICATION`
  (basic; bearer tokens are just an `Authorization` header you set).
- Exceptions: `INIT_FAILED`, `REQUEST_FAILED`, `HTTP_CLIENT_ERROR`,
  `HTTP_SERVER_ERROR`, `TOO_MANY_REQUESTS`, `TRANSFER_TIMEOUT`,
  `WALLET_ACCESS_DENIED` etc.; `GET_DETAILED_SQLERRM/GET_DETAILED_SQLCODE`
  after failures.
- **Network ACLs (11g+)**: outbound connections require ACL grants
  (`DBMS_NETWORK_ACL_ADMIN`: pre-12c `CREATE_ACL/ASSIGN_ACL`, 12c+
  `APPEND_HOST_ACE/APPEND_WALLET_ACE` with principals). Without ACL:
  ORA-24247. Grant per host/port/principal, never `*` to `PUBLIC`.
- Caveats: blocking call inside a transaction holds locks — call HTTP
  outside transactions or via queued job; timeouts and retries must be
  explicit (idempotency keys for POST); response charset vs database
  charset mojibake; TLS version/cipher support depends on wallet/JVM-free
  native stack per release — verify against target endpoint. Consider
  whether the call belongs in the database at all vs application tier.

### UTL_SMTP (mail from PL/SQL)

- Flow: `OPEN_CONNECTION(host [, port, tx_timeout]) RETURN CONNECTION` →
  `HELO/EHLO(conn, domain)` → `MAIL(conn, sender)` → `RCPT(conn,
  recipient)` per recipient → `OPEN_DATA(conn)` → `WRITE_DATA/WRITE_RAW`
  (headers, blank line, body) → `CLOSE_DATA` → `QUIT`.
  `AUTH` and `STARTTLS` procedures exist in later releases — *verify*
  floor and wallet requirements before designing authenticated submission.
- Headers are yours to build: `From`, `To`, `Subject`, `MIME-Version`,
  `Content-Type: text/plain; charset=UTF-8`, `Content-Transfer-Encoding`.
  Non-ASCII subjects need RFC 2047 encoding; bodies with non-ASCII need
  base64/quoted-printable via `UTL_ENCODE`.
- Caveats: CRLF injection through user input in headers (strip CR/LF);
  line length limits (1000 chars incl. CRLF per SMTP; wrap/base64);
  dot-stuffing handled by `WRITE_DATA` rules — check docs for lines
  starting with `.`; network ACL required (11g+, as `UTL_HTTP`);
  fire-and-forget from a transaction loses mail on rollback or sends on
  rollback — queue mail in a table and send from a job (outbox pattern).
  `UTL_MAIL` is a simpler wrapper where available/installed — check
  presence; `APEX_MAIL` only inside APEX.

## 16. Cross-cutting expert notes

- **Bind variables everywhere**: SQL and PL/SQL; literals only for
  compile-time constants. Check `V$SQL` for literal-heavy statements
  (`FORCE_MATCHING_SIGNATURE` grouping) when hard parses spike.
- **Definer vs invoker rights**: `AUTHID DEFINER` (default) runs with
  owner's privileges, roles disabled; `AUTHID CURRENT_USER` for generic
  utilities. Grant `EXECUTE` deliberately; a definer-rights package is a
  privilege boundary — review dynamic SQL inside it as security-critical.
- **Determinism/purity**: functions called from SQL should not have side
  effects; `DETERMINISTIC` declaration is a promise the optimiser trusts
  (function-based indexes) — lying corrupts index semantics.
  `RESULT_CACHE` for expensive pure lookups; mind invalidation and
  session NLS dependence.
- **Edition-based redefinition / `PLSCOPE` / conditional compilation**
  (`$IF DBMS_DB_VERSION.VERSION >= 19 $THEN ... $END`) for multi-version
  codebases — compile-time version guards beat runtime checks for syntax
  differences.
- **Sequences/identity**: `seq.NEXTVAL/CURRVAL`, identity columns (12c+);
  gaps are normal (cache, rollback, RAC) — never promise gapless numbers
  from sequences; gapless requires serialised allocation with locking
  cost. `SYS_GUID()` for distributed uniqueness.
- **ROWID/UROWID**: physical address, changes after row movement
  (`ALTER TABLE ... MOVE/SHRINK`, redefinition, export/import) — never
  store as a durable key; fine for chunking (`DBMS_PARALLEL_EXECUTE`) and
  dedupe within a statement.
- **Long identifiers**: 12.2+ allows 128-byte identifiers; pre-12.2 limit
  30 bytes still constrains mixed estates and some tools.
- **Reserved words / quoting**: quoted identifiers are case-sensitive
  forever — avoid; check new column names against `V$RESERVED_WORDS`.
- **Testing**: compile with warnings (`PLSQL_WARNINGS='ENABLE:ALL'`),
  `SHOW ERRORS`, utPLSQL for unit tests (see official references file);
  test at the lowest supported release, not only the newest.
- When in doubt, open the release-matched book from
  [`docs/oracle-official-references.md`](oracle-official-references.md):
  this file summarises; Oracle's documentation decides.

## 17. PL/SQL language reference — 10g baseline to 19c/21c/26

Source map (original synthesis, no copied manual text): the historical
10g Release 1 *PL/SQL User's Guide and Reference* (B10807-01) supplied by
the maintainer, checked against current official books: 19c PL/SQL
Language Reference (`lnpls/`) and Packages and Types Reference (`arpls/`),
21c `arpls/` release changes, and Release 26 `arpls/`. The 10g book is a
language baseline, not proof of modern defaults: anything involving JSON,
identity columns, SQL macros, native BOOLEAN in SQL, duality views,
DBMS_CLOUD/AI packages or current licensing must be verified in the
release-matched book.

### Blocks, declarations, scope
- Anonymous block / procedure / function / package / trigger / type body:
  `DECLARE ... BEGIN ... EXCEPTION ... END;` Declarations are visible
  only in their block and nested blocks; inner declarations shadow outer
  ones — qualify with block labels (`<<outer>>`, `outer.var`) in reviews.
- `%TYPE` anchors a variable to a column/variable type; `%ROWTYPE` to a
  row shape. Expert use: survives column widening, but does not carry
  constraints, defaults or NOT NULL guarantees into PL/SQL.
- `CONSTANT`, `NOT NULL` initialised declarations and subtypes with range
  checks (`SUBTYPE pct IS NUMBER(5,2) RANGE 0..100;`) move validation to
  declaration time. Subtype constraint violations raise `VALUE_ERROR`.
- Parameter modes: `IN` (default, read-only), `OUT`, `IN OUT`; `NOCOPY`
  is a hint for large OUT/IN OUT structures — aliasing side effects make
  it unsafe when the same variable is passed twice. Named notation
  (`p_id => v_id`) is mandatory style for >3 parameters in expert code.
- Overloading: same name, different parameter family/count. Cannot
  overload on return type alone; `NUMBER` vs `PLS_INTEGER` overloads are
  ambiguous-prone — avoid in public APIs.

### Datatypes that bite experts
- `VARCHAR2(n BYTE|CHAR)`: always declare `CHAR` semantics explicitly in
  multilingual estates; PL/SQL max 32767 bytes vs SQL 4000 (32767 with
  extended types 12c+, `MAX_STRING_SIZE=EXTENDED` — one-way change).
- `NUMBER(p,s)` exact decimal; `BINARY_FLOAT/DOUBLE` IEEE, faster but
  inexact, with `BINARY_DOUBLE_NAN/INFINITY` constants; `PLS_INTEGER`
  machine arithmetic, overflow raises instead of widening — use for loop
  counters, not money.
- `DATE` includes time to the second; `TIMESTAMP [WITH [LOCAL] TIME
  ZONE]`; `INTERVAL YEAR TO MONTH / DAY TO SECOND`. `SYSDATE` vs
  `SYSTIMESTAMP` vs `CURRENT_TIMESTAMP` (session zone) — pick one clock
  per system and document it.
- `BOOLEAN` is PL/SQL-only until SQL BOOLEAN in 23ai; pre-23ai APIs cross
  SQL boundary as `NUMBER(1)`/`VARCHAR2(1)` with explicit domain checks.
- LOBs: `CLOB/BLOB/NCLOB/BFILE`; temporary LOBs must be freed
  (`DBMS_LOB.FREETEMPORARY`) in long sessions; `DBMS_LOB` chunking beats
  string concatenation for large payloads. `LONG/LONG RAW` are legacy:
  no new design, migration path to LOB required.
- Collections: associative arrays (`INDEX BY PLS_INTEGER/VARCHAR2`,
  PL/SQL-only), nested tables and VARRAYs (SQL-visible types). Methods:
  `COUNT/FIRST/LAST/NEXT/PRIOR/EXISTS/EXTEND/TRIM/DELETE`; dense vs sparse
  matters before `FOR i IN 1..COUNT` — use `FIRST..LAST` with `EXISTS`
  or `NEXT` traversal for sparse arrays.

### Control flow and NULL logic
- Three-valued logic: comparisons with NULL yield UNKNOWN; `IF cond THEN`
  treats UNKNOWN as not-true. Expert pattern: `IF cond IS TRUE/FALSE`
  only where supported, otherwise explicit `NVL`/domain guards.
- `CASE` searched vs simple; missing ELSE raises `CASE_NOT_FOUND` in
  statement form, returns NULL in expression form — know which you wrote.
- Loops: basic `LOOP/EXIT WHEN`, `WHILE`, numeric `FOR` (bounds evaluated
  once, loop index implicitly declared and read-only), cursor `FOR`.
  `CONTINUE [WHEN]` is 11g+. Labels + `EXIT label WHEN` for nested loops;
  `GOTO` only for generated code / error exits, never business flow.
- Short-circuit: `AND/OR` in PL/SQL may not short-circuit like SQL
  predicate ordering — never hide required side effects or division
  guards inside boolean expressions.

### SQL inside PL/SQL
- `SELECT ... INTO` raises `NO_DATA_FOUND` / `TOO_MANY_ROWS`; use
  aggregate `MAX()` trick or cursor fetch when absence is normal flow,
  and document which semantics the API promises.
- Implicit cursor attributes `SQL%ROWCOUNT/%FOUND/%NOTFOUND/%ISOPEN`
  immediately after DML; capture `SQL%ROWCOUNT` before any other SQL.
- Explicit cursors: `OPEN/FETCH/CLOSE`, `FOR UPDATE [OF col] [NOWAIT|
  WAIT n|SKIP LOCKED]` (SKIP LOCKED 11g+), `WHERE CURRENT OF`. Ref
  cursors (`SYS_REFCURSOR`, strong/weak) for dynamic result sets; caller
  owns closing.
- Bulk: `FORALL ... SAVE EXCEPTIONS` + `SQL%BULK_EXCEPTIONS`,
  `BULK COLLECT ... LIMIT n` to bound PGA. Row-by-row loops over SQL are
  a review blocker unless justified by per-row logic that cannot be set-based.
- Dynamic SQL: `EXECUTE IMMEDIATE ... USING binds RETURNING INTO`;
  `DBMS_SQL` when bind/column counts are unknown at compile time.
  Identifiers cannot be binds: whitelist + `DBMS_ASSERT` (see security
  checklist). Native dynamic SQL recompiles per distinct text — bind.

### Exceptions
- Predefined: `NO_DATA_FOUND (ORA-01403)`, `TOO_MANY_ROWS (-01422)`,
  `DUP_VAL_ON_INDEX (-00001)`, `VALUE_ERROR (-06502)`,
  `INVALID_NUMBER (-01722)`, `ZERO_DIVIDE (-01476)`,
  `CURSOR_ALREADY_OPEN`, `INVALID_CURSOR`, `LOGIN_DENIED`,
  `NOT_LOGGED_ON`, `PROGRAM_ERROR`, `STORAGE_ERROR`, `TIMEOUT_ON_RESOURCE`.
- `PRAGMA EXCEPTION_INIT(name, -20xxx)` maps user errors;
  `RAISE_APPLICATION_ERROR(-20000..-20999, msg [, keep_errors])` is the
  API boundary tool. Never swallow `WHEN OTHERS` without re-raise or a
  logged, typed translation; capture `SQLCODE/SQLERRM` plus
  `DBMS_UTILITY.FORMAT_ERROR_BACKTRACE` (10g+) and
  `FORMAT_CALL_STACK` before handling.
- Exception propagation rolls back the failing statement, not the
  transaction: decide explicitly `COMMIT/ROLLBACK/SAVEPOINT` at API
  boundaries; autonomous transactions only for logging/audit patterns.

### Packages, triggers, objects
- Package spec = contract, body = implementation; package state persists
  per session (initialisation section runs once) — dangerous with
  connection pooling: reset state or use `SERIALLY_REUSABLE` deliberately.
- `PRAGMA RESTRICT_REFERENCES` is legacy purity; modern: `DETERMINISTIC`,
  `RESULT_CACHE`, `PARALLEL_ENABLE` declarations with honest semantics.
- Triggers: row/statement, `BEFORE/AFTER/INSTEAD OF`, compound triggers
  (11g+) solve mutating-table patterns; `:OLD/:NEW`, `REFERENCING`.
  Business logic in triggers is hidden coupling — prefer package APIs,
  triggers for audit/derived-column guards only.
- Object types: constructors, `MAP/ORDER` methods, `SELF`, inheritance
  `UNDER`, `FINAL/NOT FINAL`, `INSTANTIABLE`; type evolution
  (`ALTER TYPE ... CASCADE`) has dependent-object invalidation costs —
  version types like APIs in long-lived estates.
- External procedures / Java stored procedures / MLE JavaScript (21c+):
  verify edition, privileges (`CREATE LIBRARY`, Java permissions) and
  whether the logic belongs in-database at all.

### What changed after the 10g baseline (verify per release)
- 11g: `CONTINUE`, compound triggers, `REGEXP_COUNT`, `LISTAGG`,
  `DBMS_PARALLEL_EXECUTE`, result cache maturity, edition-based redefinition.
- 12c: identity columns, `FETCH FIRST`, JSON SQL functions (12.1.0.2+),
  `MATCH_RECOGNIZE`, extended string sizes, 128-byte identifiers (12.2),
  `VALIDATE_CONVERSION` (12.2).
- 18c/19c: `DBMS_SESSION.SLEEP` (18c), polymorphic table functions,
  private temporary tables, automatic indexing contexts, Spatial included
  in EE/SE2 from 19c (licensing — verify contract).
- 21c: native JSON type, SQL macros, blockchain/immutable tables,
  `DBMS_MLE`, `SDO_TOLERANCE`.
- 23ai/26: SQL BOOLEAN, duality views, `RETURNING OLD/NEW`, vector
  search, `DBMS_CLOUD_AI`/agent packages in Release 26 books — treat as
  fast-moving: cite exact RU page, never extrapolate to 19c estates.
