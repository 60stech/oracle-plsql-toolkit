# DBA operations checklist

Companion to `docs/database-administration-reference.md`. Original
synthesis; verify procedures in the Administrator's Guide for your
exact release update before production use.

## Before
- [ ] Host, service, CDB/PDB and current container confirmed
      (`SHOW CON_NAME`, `V$PDBS`).
- [ ] Version, RU, edition and relevant options recorded.
- [ ] Blast radius stated: instance / CDB / PDB / schema / object.
- [ ] Backup or restore point verified; inverse script tested.
- [ ] Change window, owner, rollback trigger, comms agreed.
- [ ] No passwords/wallets in scripts, tickets or chat.

## During
- [ ] One change at a time, logged with timestamp and scope
      (`SCOPE=SPFILE|MEMORY|BOTH` for parameters).
- [ ] Alert log watched; stop on unexpected ORA-00600/07445.
- [ ] No OS-level deletion of redo/control/data/archive files.
- [ ] No hidden `_` parameters without Oracle Support direction.

## After
- [ ] Objects valid (`DBA_OBJECTS`, `DBA_ERRORS`), PDB open modes saved.
- [ ] Scheduler/autotask jobs green; statistics state deliberate.
- [ ] App smoke test + key SQL plans compared with before-evidence.
- [ ] Backup taken after structural change; FRA/space re-checked.
- [ ] Change log updated: what, why, evidence, rollback status.

## Never as routine
`SHUTDOWN ABORT` · killing critical background processes · direct DML
on SYS dictionary · disabling archivelog to save space · unbounded
autoextend · `DBA` role for application users · AWR/ASH on unlicensed
edition · traditional `exp` on 23ai/26ai (use Data Pump).
