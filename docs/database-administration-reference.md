# Oracle Database administration reference (DBA operations)

Original synthesis by 60s Tech for expert developers/DBAs. It is **not**
copied from Oracle manuals and does not replace them. Baseline structure
follows the maintainer-supplied *Administrator's Guide 12c Release 1
(12.1)*, E41484-15 (July 2017):
https://docs.oracle.com/database/121/ADMIN/E41484-15.pdf
Version notes and official links cover 19c, 21c, 23ai and 26ai; always
verify against the book for your exact release update (RU) before acting
on production. Links do not work offline; this file is the offline part.

Official Administrator's Guide entry points:
- 12.1 PDF: https://docs.oracle.com/database/121/ADMIN/E41484-15.pdf
- 19c: https://docs.oracle.com/en/database/oracle/oracle-database/19/admin/index.html
- 21c: https://docs.oracle.com/en/database/oracle/oracle-database/21/admin/index.html
- 23ai portal (open Administrator's Guide from there):
  https://docs.oracle.com/en/database/oracle/oracle-database/23/
- 26ai: https://docs.oracle.com/en/database/oracle/oracle-database/26/admin/index.html

Companion books (separate from the Administrator's Guide, link via the
release portal): Backup and Recovery User's Guide/Reference (RMAN),
Multitenant Administrator's Guide (CDB/PDB), Database Security Guide,
Performance Tuning Guide, Database Upgrade Guide, Net Services
Administrator's Guide, ASM Administrator's Guide, Data Guard and RAC
guides. Do not improvise RMAN/Data Guard/RAC procedures from this file.

## 0. Safety gate before any DBA operation

Establish and write down, every time:

1. **Target**: host, Oracle home, SID/service, CDB vs PDB name, container
   you are connected to (`SHOW CON_NAME`, `V$DATABASE.CDB`,
   `V$CONTAINERS`). Wrong-container DDL is the classic multitenant error.
2. **Version + RU + edition**: `V$VERSION`, `DBA_REGISTRY_HISTORY`,
   `V$OPTION` where relevant. Edition and options decide legality
   (partitioning, compression, Diagnostics/Tuning Pack, Spatial, RAC).
3. **Blast radius**: instance, CDB root, one PDB, one schema, one object?
   Common vs local users/roles/objects (`CONTAINER=ALL|CURRENT`).
4. **Reversibility**: backup/restore point, flashback, DDL inverse script,
   Data Pump export of affected schema. No inverse = change window +
   explicit approval, not an ad-hoc command.
5. **Evidence before/after**: dictionary query output, alert log excerpt,
   AWR/ASH snapshot ids if licensed, row counts/checksums for data moves.
6. **Never** paste SYS/SYSTEM passwords, wallet contents or connection
   strings into tickets, scripts or chat. Use OS authentication, wallet,
   or `CONNECT / AS SYSDBA` on the host under change control.

Red flags — stop and escalate instead of improvising: `SHUTDOWN ABORT`
as routine, killing PMON/SMON/DBWn/LGWR, deleting redo/control/data
files at OS level, `_`-prefixed hidden parameters without Oracle Support
direction, `ALTER SYSTEM ... SCOPE=MEMORY` forgotten after restart,
direct DML on `SYS` dictionary tables, `DROP TABLESPACE ... INCLUDING
CONTENTS AND DATAFILES` without verified backup, disabling archivelog
to "save space" on a database that needs point-in-time recovery.

## 1. Version map: what changed after the 12.1 baseline

- **12.1 (baseline PDF)**: multitenant introduced (CDB/PDB optional),
  unified auditing introduced, `VARCHAR2` extended to 32767 with
  `MAX_STRING_SIZE=EXTENDED`, invisible columns, adaptive plans.
  Treat 12.1 defaults as historical: many were changed or desupported.
- **12.2/18c**: PDB lockdown profiles, PDB refreshable clones, more
  online maintenance; innovation releases, short support windows.
- **19c (long-term support)**: the safe enterprise baseline for years.
  Automatic indexing, hybrid partitioned tables, real-time statistics,
  SQL quarantine, Data Guard DML redirection. Most 12.1 admin skills
  transfer, but check deprecations per RU.
- **21c**: **multitenant is the only supported architecture** — every
  database is a CDB with PDBs; non-CDB is desupported. Blockchain/
  immutable tables, native JSON binary type, `IF EXISTS` DDL in later
  RUs. Innovation release: plan the jump to a long-term release.
- **23ai (long-term support)**: BOOLEAN in SQL, schema privileges,
  read-only PDB users, `DB_DEVELOPER_ROLE`, JSON Relational Duality,
  AI Vector Search, select without `FROM DUAL` in many contexts.
  Desupported/deprecated items include original `exp` export, EM
  Express, DBUA and 10G password verifier — verify the exact list in
  the 23ai Upgrade Guide for your RU.
- **26ai**: successor long-term line. Per the 26ai Administrator's
  Guide changes: traditional auditing desupported (unified auditing is
  the path), EM Express desupported, Data Recovery Advisor (DRA) and
  its RMAN `LIST/ADVISE/REPAIR/CHANGE FAILURE` commands desupported,
  original `exp` desupported (use Data Pump `expdp`), Enterprise User
  Security and Persistent Memory Database deprecated. RAC
  policy-managed deployment desupported; use `SYSRAC` for RAC admin,
  `SYSASM` for ASM. Always re-check: 26ai books move fast.

Rule: a procedure proven on 12.1 is a hypothesis on 19c/23ai/26ai until
the release-specific book and a test instance confirm it.

## 2. Instance lifecycle and parameters

- Startup states: `NOMOUNT` (instance only, parameter file read) →
  `MOUNT` (control file read) → `OPEN` (data files/redo opened, undo
  recovery). `STARTUP RESTRICT` for maintenance; `ALTER DATABASE OPEN
  READ ONLY` for reporting/standby-style access.
- Shutdown: `NORMAL` waits for sessions, `IMMEDIATE` rolls back and
  disconnects (normal maintenance choice), `TRANSACTIONAL` waits for
  transactions, `ABORT` only for a hung instance — next startup does
  crash recovery and it can take long; never script ABORT routinely.
- RAC/Grid Infrastructure: use `srvctl` for database/instance/service
  start-stop, not ad-hoc SQL*Plus per node; Oracle Restart (single
  instance) likewise via `srvctl`. PDBs are Clusterware resources on
  21c+ RAC.
- Parameters: SPFILE is the norm. `ALTER SYSTEM SET x=y SCOPE=SPFILE`
  (next restart), `SCOPE=MEMORY` (now only), `SCOPE=BOTH` when dynamic.
  Record which scope you used in the change log; "it reverted after
  restart" is almost always a MEMORY-only change.
- Inspect before changing: `V$PARAMETER` / `V$SPPARAMETER`
  (`ISDEFAULT`, `ISMODIFIED`), `V$SYSTEM_PARAMETER` in CDB context.
  Memory: `MEMORY_TARGET` (AMM) vs `SGA_TARGET`+`PGA_AGGREGATE_TARGET`
  (ASMM) — do not mix models blindly; HugePages on Linux usually pairs
  with manual SGA sizing and disables AMM. Check `V$SGAINFO`,
  `V$PGASTAT`, `V$MEMORY_DYNAMIC_COMPONENTS` before resizing.
- Processes/sessions: `PROCESSES`/`SESSIONS`/`TRANSACTIONS` sizing with
  headroom; ORA-00018/00020 means raise deliberately, not by folklore.
  Background process names in `V$BGPROCESS`; a missing critical process
  is an incident, not a tuning task.
- Character set is chosen at creation (`AL32UTF8` default for new DBs);
  changing it later is a migration project (CSALTER is narrow and
  risky), not an `ALTER`. National character set and `NLS_*` session
  settings affect sorting/comparison: test, don't assume.

## 3. Multitenant CDB/PDB administration (12c+, mandatory 21c+)

- Root (`CDB$ROOT`) holds common users/roles/objects (`C##` prefix by
  default, `COMMON_USER_PREFIX`); each PDB has local users/objects.
  `SEED` (`PDB$SEED`) is the template — never store app data there.
- Create PDBs from seed, clone (local/remote, refreshable), or plug in
  an unplugged PDB with its XML manifest; verify compatibility with
  `DBMS_PDB.CHECK_PLUG_COMPATIBILITY` and read `PDB_PLUG_IN_VIOLATIONS`
  after plugging in — violations left unresolved block clean upgrades.
- Open mode per PDB: `ALTER PLUGGABLE DATABASE pdb OPEN [READ ONLY|
  RESTRICTED]`; save state (`ALTER PLUGGABLE DATABASE pdb SAVE STATE`)
  or PDBs stay closed after CDB restart — a classic "database is up but
  app cannot connect" cause. Check `V$PDBS.OPEN_MODE`, `DBA_PDBS`.
- Resource isolation: PDB-level `CPU_COUNT`/shares via Resource Manager
  CDB plan, I/O and memory limits where edition allows; test noisy-
  neighbour behaviour, don't trust defaults on consolidated hosts.
- Backups can be whole-CDB or per-PDB (RMAN); patching/upgrade is at
  CDB level and affects every PDB — schedule and communicate as such.
- Application containers/roots exist for shared app models; only adopt
  with a designed common-object strategy, otherwise they add upgrade
  complexity for no benefit.

## 4. Storage: tablespaces, data files, redo, control, undo, temp

- Tablespace types: permanent (data), undo, temporary; locally managed
  with automatic segment space management (ASSM) is the default choice;
  dictionary-managed and manual segment management are legacy.
  Bigfile tablespaces simplify very large single-file cases but change
  backup/parallelism trade-offs — decide per workload.
- Data files: autoextend with a deliberate `MAXSIZE` (unbounded
  autoextend fills disks at 03:00); monitor `DBA_DATA_FILES`,
  `DBA_FREE_SPACE`, `DBA_TABLESPACE_USAGE_METRICS`; alert on percent
  used **and** absolute free GB with growth rate. ASM disk groups:
  check redundancy, rebalance status (`V$ASM_OPERATION`) and usable
  free space, not raw free space.
- Moving/shrinking: `ALTER TABLE ... MOVE`, `ALTER INDEX ... REBUILD
  ONLINE`, `DBMS_REDEFINITION` for online reorg with dependencies;
  segment shrink (`ALTER TABLE ... SHRINK SPACE`) needs row movement
  enabled and re-checks triggers/indexes. Every reorg invalidates
  plans: regather statistics and watch SQL performance after.
- Redo: multiplex online redo log groups/members across failure
  domains; size groups so log switches are minutes apart under peak,
  not seconds (checkpoint pressure) nor hours (recovery time). Check
  `V$LOG`, `V$LOGFILE`, `V$LOG_HISTORY`, switch frequency in alert log.
- Archivelog mode is required for hot backup and point-in-time
  recovery; archive destinations need space monitoring and a tested
  deletion policy (RMAN `DELETE ARCHIVELOG` after backup, never OS
  `rm`). Fast Recovery Area (FRA): `DB_RECOVERY_FILE_DEST(_SIZE)`,
  watch `V$RECOVERY_FILE_DEST` percent used — a full FRA stops
  archiving and then the database.
- Control files: multiplexed, backed up by RMAN (`CONFIGURE
  CONTROLFILE AUTOBACKUP ON`); know the difference between restoring
  control file, redo and data files before an incident, not during.
- Undo: automatic undo management, `UNDO_TABLESPACE`, retention
  (`UNDO_RETENTION`, guarantee only with space planning). ORA-01555
  snapshot-too-old = long query + undo overwritten: fix query/commit
  pattern and retention together; check `V$UNDOSTAT`, `DBA_UNDO_EXTENTS`.
- Temporary tablespace/groups: sorts, hash joins, global temporary
  tables. ORA-01652 = temp exhausted: find the SQL/session
  (`V$TEMPSEG_USAGE`, `V$SORT_USAGE`) before just adding files; temp
  files are not backed up and can be recreated.

## 5. Users, privileges, roles, profiles

- Least privilege: app users get `CREATE SESSION` + object privileges
  via roles or package `EXECUTE`, not `DBA`, not `RESOURCE` folklore
  (modern `RESOURCE` is narrower than old habits assume; `CONNECT`
  today is essentially `CREATE SESSION` + `SET CONTAINER`).
- Administrative privileges are separated: `SYSDBA`, `SYSOPER`,
  `SYSBACKUP`, `SYSDG`, `SYSKM`, `SYSRAC`, `SYSASM` — grant the narrow
  one. Password file (`orapwd`) members in `V$PWFILE_USERS`; keep
  admin passwords synchronised and rotated under change control.
- Profiles control password lifetime/complexity (verify function),
  failed-login lockout, idle/connect time and resource limits (the
  latter need `RESOURCE_LIMIT=TRUE` and Resource Manager is preferred
  for CPU). Check `DBA_PROFILES`, `DBA_USERS` (account status, expiry,
  `READ_ONLY` on 23ai+), `DBA_SYS_PRIVS`, `DBA_TAB_PRIVS`,
  `DBA_ROLE_PRIVS`, `SESSION_PRIVS` for effective rights.
- Roles in definer-rights PL/SQL are not active for privilege checks on
  referenced objects: grant directly to the package owner or use
  invoker rights deliberately. Document this in every security review.
- 23ai+: schema privileges simplify grants across a schema — audit
  them via `DBA_SCHEMA_PRIVS`/`SESSION_SCHEMA_PRIVS`; they exclude
  administrative accounts by design. `DB_DEVELOPER_ROLE` is for dev
  schemas, not production app users.
- Auditing: unified auditing (12c+) with policies
  (`CREATE AUDIT POLICY`, `AUDIT POLICY ...`), trail in
  `UNIFIED_AUDIT_TRAIL`; traditional auditing is legacy and
  desupported in 26ai. Purge/retain the trail deliberately
  (`DBMS_AUDIT_MGMT`) or it becomes its own storage incident.
- Encryption: TDE tablespace/column encryption needs keystore/wallet
  management (`ADMINISTER KEY MANAGEMENT`), backup of keys separate
  from data backups, and edition/option checks. Losing the wallet =
  losing the data; rehearse keystore backup/restore.

## 6. Schema objects: tables, indexes, constraints, statistics

- Tables: heap is default; index-organized, external, global temporary,
  partitioned (range/list/hash/composite; interval and reference
  partitioning reduce maintenance) chosen by access pattern and
  lifecycle (purge by partition drop/exchange beats mass `DELETE`).
  Compression (basic/advanced) is edition/option-sensitive: verify
  licence before enabling, measure CPU vs I/O on real data.
- Indexes: B-tree default; bitmap for low-cardinality warehouse
  predicates (not OLTP DML-heavy), function-based for expression
  predicates, invisible indexes to test dropping safely. Unusable
  indexes after direct-path loads must be rebuilt or queries fail/
  degrade. Monitor usage (`ALTER INDEX ... MONITORING USAGE`,
  `V$OBJECT_USAGE`) before dropping — one week may miss month-end.
- Constraints: primary/unique keys, foreign keys (index the FK columns
  to avoid TM lock escalation on parent DML), check constraints,
  `RELY`/`NORELY` and `NOVALIDATE` states affect optimizer trust:
  know which state each constraint is in (`DBA_CONSTRAINTS.STATUS/
  VALIDATED/RELY`). Deferrable constraints change transaction design.
- Statistics: optimizer statistics are admin responsibility.
  `DBMS_STATS.GATHER_TABLE_STATS`/`GATHER_SCHEMA_STATS` with method
  options decided by data skew (histograms), incremental stats for
  partitioned tables, pending stats + publish for controlled rollout,
  locked stats for volatile staging tables. Stale stats
  (`DBA_TAB_STATISTICS.STALE_STATS`) after bulk loads = plan flips.
  Automatic stats job runs in maintenance windows — verify it actually
  completes (`DBA_AUTOTASK_JOB_HISTORY`) and finishes before peak.
- Invalid objects after DDL/patching: recompile with `utlrp.sql` or
  `DBMS_UTILITY.COMPILE_SCHEMA`, then check `DBA_OBJECTS` for remaining
  `INVALID` and `DBA_ERRORS`; invalid SYS objects after upgrade are a
  stop condition, not noise.
- Sequences/identity: cache size vs gaps on RAC/restart; `ORDER` only
  when required (serialises). Identity columns 12c+; sequence+trigger
  is the 11g fallback. Synonyms/views hide location, not privileges.

## 7. Scheduler, Resource Manager, maintenance windows

- `DBMS_SCHEDULER` jobs/programs/schedules/chains replace `DBMS_JOB`
  (legacy). Every job: owner, credential (external jobs), logging
  level, restartability, and failure alerting. Check
  `DBA_SCHEDULER_JOBS`, `DBA_SCHEDULER_JOB_RUN_DETAILS` — a job that
  "runs" and fails silently is worse than no job.
- Maintenance windows drive autotasks (stats, SQL tuning advisor,
  segment advisor). Align windows with real low-load periods; a window
  overlapping batch peak turns autotasks into contention.
- Resource Manager: consumer groups, plans, directives (CPU, parallel
  degree, undo, idle time). In CDBs, CDB plan allocates among PDBs,
  PDB plan among sessions. Test plan switches; a mis-set directive can
  starve the very batch it protects. Profiles are not a substitute.
- Parallel execution: degree, `PARALLEL` hints/`ALTER ... PARALLEL`,
  parallel DML needs explicit enablement per session and commits
  semantics differ. Watch PX server pool exhaustion (`V$PX_PROCESS`)
  during concurrent batch + reporting.

## 8. Backup, recovery, Data Pump (overview — use the RMAN book)

- Strategy first: RPO/RTO decide archivelog, backup frequency, standby
  (Data Guard) and flashback. A backup that was never restore-tested
  is a hope, not a backup: schedule restore drills to an isolated host.
- RMAN essentials: `CONFIGURE` retention policy, channels, compression,
  control file autobackup; `BACKUP DATABASE PLUS ARCHIVELOG`,
  `VALIDATE`/`RESTORE ... VALIDATE`, `REPORT OBSOLETE`,
  `CROSSCHECK` before deleting. Catalog vs control-file-only records:
  decide and document; know where backups physically are.
- Recovery scenarios to rehearse: lost data file (online restore if
  archivelog), lost redo group, lost control file, dropped table
  (flashback drop / recycle bin, flashback table to timestamp,
  flashback database with restore points), block corruption
  (`DBMS_REPAIR`, RMAN block media recovery), PDB-level point-in-time.
- Data Pump (`expdp`/`impdp`) for schema moves, refreshes and logical
  backups; it is not a substitute for RMAN physical backup. Original
  `exp`/`imp` are desupported in 23ai/26ai — migrate scripts now.
  Mind directory objects, dump file security (they contain data),
  `REMAP_SCHEMA/TABLESPACE`, and version compatibility of dump sets.
- Standby/Data Guard and RAC are separate disciplines with their own
  books and licensing; this reference only flags the decision points.

## 9. Monitoring and diagnosis

Daily evidence queries (adapt, don't cargo-cult):

```sql
SELECT name, open_mode, database_role, log_mode, flashback_on
FROM   v$database;
SELECT con_id, name, open_mode, restricted FROM v$pdbs;
SELECT tablespace_name, used_percent FROM dba_tablespace_usage_metrics
WHERE  used_percent > 85 ORDER BY used_percent DESC;
SELECT * FROM v$recovery_file_dest;            -- FRA pressure
SELECT inst_id, event, total_waits, time_waited_micro/1e6 secs
FROM   gv$system_event WHERE wait_class <> 'Idle'
ORDER  BY time_waited_micro DESC FETCH FIRST 15 ROWS ONLY;  -- 12c+
SELECT sid, serial#, username, status, event, seconds_in_wait, sql_id
FROM   v$session WHERE status = 'ACTIVE' AND username IS NOT NULL;
SELECT blocking_session, sid, serial#, event, seconds_in_wait
FROM   v$session WHERE blocking_session IS NOT NULL;
```

- Alert log + ADR (`V$DIAG_INFO`, `adrci`): ORA-00600/07445 internal
  errors, checkpoint and archiver messages live here. Read the alert
  log after every incident and patch; archive/rotate trace files with
  a retention policy.
- AWR/ASH/ADDM and SQL Tuning/Access Advisors need Diagnostics/Tuning
  Pack licensing on Enterprise Edition — verify before use, including
  in scripts inherited from others. `V$SQL`, `V$SESSION`, Statspack
  (where still used) and `DBMS_XPLAN.DISPLAY_CURSOR` with actual rows
  are the no-pack evidence path. Never enable AWR-derived features on
  Standard Edition by accident.
- Wait-event method: DB time breakdown first (CPU vs waits), then top
  SQL by elapsed/buffer gets/executions (`V$SQLSTATS`), then plan and
  statistics. Tuning by parameter folklore without wait evidence is
  prohibited in this toolkit's reviews.
- Space, sessions, undo, temp, FRA, archive destination, listener and
  scheduler failures need proactive alerts with thresholds **and**
  trend (growth per day), routed to a human who can act.

## 10. Distributed data, links, materialized views

- Database links: private vs public, fixed-user vs connected-user;
  credentials in links are a security review item. Distributed
  transactions need commit-point strength planning and in-doubt
  transaction handling (`DBA_2PC_PENDING`) — rehearse `COMMIT FORCE`
  governance before you need it.
- Materialized views: refresh method (fast needs MV logs and rowid/
  primary-key rules), refresh groups, query rewrite trust
  (`QUERY_REWRITE_INTEGRITY`). Stale MVs serving reports silently is a
  data-quality incident: monitor `DBA_MVIEWS.LAST_REFRESH_DATE` and
  staleness, alert on failed refresh jobs.
- Streams/Advanced Replication are legacy; GoldenGate is the strategic
  replication path with its own licensing and admin book.

## 11. Patching, upgrade, migration

- Distinguish Release Updates (RU), Release Update Revisions and
  one-off patches; apply with `opatch`/`datapatch` per the patch
  README, in a cloned/test environment first, with pre/post dictionary
  checks (`DBA_REGISTRY`, invalid objects, component status).
- Upgrade path: read the Upgrade Guide deprecation/desupport list for
  source **and** target; run preupgrade tooling, fix timezone file
  version (`V$TIMEZONE_FILE`) and invalid objects before, not after.
  Non-CDB → CDB conversion is part of any 21c+ move.
- SQL Plan Management / baselines and `OPTIMIZER_FEATURES_ENABLE` are
  controlled-transition tools, not permanent crutches: plan to capture,
  evolve and drop baselines deliberately. Real Application Testing
  (SQL Performance Analyzer, Database Replay) is separately licensed.
- Every upgrade: verified backup/restore point, rollback decision
  point, application regression window, statistics strategy, and a
  written go/no-go checklist signed by a human.

## 12. Checklists

### Daily (5 minutes, automated where possible)
- [ ] DB/PDB open modes and roles as expected; no restricted surprises.
- [ ] Alert log: new ORA- errors, archiver/checkpoint warnings.
- [ ] Last RMAN backup success + archivelog backup; FRA percent used.
- [ ] Tablespace/ASM usable free space with growth trend.
- [ ] Scheduler/autotask failures in last 24h; invalid objects count.
- [ ] Blocking sessions, long-running SQL, undo/temp pressure.

### Weekly
- [ ] Restore validation (`RESTORE DATABASE VALIDATE` or drill subset).
- [ ] Stale statistics, unusable indexes, constraint states audit.
- [ ] Audit trail volume/purge; dormant accounts and privilege grants.
- [ ] Top SQL by DB time reviewed; plan flips investigated.
- [ ] Patch/RU currency vs Oracle CPU calendar; support status check.

### Before any production change
- [ ] Target container/version/edition confirmed in writing.
- [ ] Backup/restore point verified; inverse script written and tested.
- [ ] Window, owner, rollback trigger and communication agreed.
- [ ] Before-evidence captured (counts, plans, dictionary state).
- [ ] After-checks defined: objects valid, jobs green, app smoke test.

### Incident first hour
- [ ] Preserve evidence: alert log, trace files, `V$SESSION` snapshot.
- [ ] Classify: instance down, PDB closed, space, archiver stuck,
      locking, runaway SQL, corruption, network/listener.
- [ ] Stabilise before root-causing; one change at a time, logged.
- [ ] Communicate impact/ETA; escalate to Oracle Support with SR,
      diagnostics (`adrci` incident packages) when internal errors hit.

## 13. What this reference does not cover

Installation media specifics per platform, RAC/ASM/Grid Infrastructure
deep administration, Data Guard broker operations, GoldenGate,
Exadata/OCI service administration, APEX/ORDS administration, and
licence compliance advice. Each has an official book or service doc;
the skill must say so and link the release-specific source instead of
guessing. Licensing statements here are prompts to verify with Oracle
licensing documentation/your contract, never legal advice.
