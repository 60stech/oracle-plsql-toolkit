# Release checklist / Checklist rilascio
- [ ] Scripts idempotent; safe to re-run after partial failure
- [ ] Order: tables -> sequences -> specs -> bodies -> grants -> jobs
- [ ] Invalid objects checked (USER_OBJECTS/USER_ERRORS) after deploy
- [ ] utPLSQL suite green on target version
- [ ] Rollback script tested on a copy
- [ ] Scheduler jobs (DBMS_SCHEDULER) recreated/verified, not DBMS_JOB
- [ ] Statistics gathered where data volume changed materially
