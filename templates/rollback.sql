-- Rollback for migration.sql — test on a copy first.
WHENEVER SQLERROR EXIT FAILURE ROLLBACK
-- Restore previous package version from source control, then:
-- ALTER TABLE employees DROP COLUMN cost_center;
