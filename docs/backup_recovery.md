# Backup and Recovery

## Backup format and protection

`scripts/backup_database.py` invokes PostgreSQL's custom-format `pg_dump`. It reads configuration from the ignored root `.env` by default, accepts `--env-file` for another local settings file, and passes the database password through the child process environment rather than a command argument. The output directory is restricted to owner access and each backup file to owner read/write. Backups are ignored by Git.

Install PostgreSQL client tools compatible with the server major version, then run:

```bash
cd backend
.venv/bin/python ../scripts/backup_database.py
.venv/bin/python ../scripts/backup_database.py --output /secure/local/path/finsight.dump
```

Do not store backups in source control or an unencrypted shared folder. Encrypt backups before off-host transfer, restrict access to a separate backup identity, and verify checksums. The scripts do not implement cloud upload, encryption key management, or retention deletion.

For a production settings file, pass `--env-file .env.production`. When running the command from the host, set `POSTGRES_SSLROOTCERT` to the host path of the trusted CA certificate; the path inside the Compose container is not a host path.

## Restore to a new isolated database

The restore script refuses to overwrite an existing database and accepts only a target name beginning `finsight_restore_test_`. It never accepts the configured production database name. It creates a new database, restores with `pg_restore`, and reports its transaction count and owner distribution. A partial database is retained if restore fails so an operator can inspect it; do not silently drop it.

```bash
cd backend
.venv/bin/python ../scripts/restore_database.py \
  ../backups/finsight_YYYYMMDDTHHMMSSZ.dump \
  --target-database finsight_restore_test_drill
```

Use a unique target suffix for each exercise. Verify the restored Alembic revision, table counts, owner counts, authentication/session behavior, and application health. Only after review, remove the specifically named disposable restore database using a separately confirmed administrative procedure. Never remove the original database volume as part of a restore drill.

## Retention and recovery objectives

Suggested starting policy, to be approved by the data owner:

- Daily encrypted backups, retained for 14 days.
- Weekly backups, retained for 8 weeks.
- Monthly backups, retained for 12 months.
- At least one encrypted, access-controlled copy outside the production account/region.
- A restore drill at least quarterly and before risky schema migrations.

Set contractual RPO/RTO targets with the service owner before production. Azure PostgreSQL automated backups/PITR should supplement—not replace—independent exports and restore exercises. Validate whether backup retention, geo-redundancy, and long-term retention add cost in the selected region.

## Phase 10 restore validation

An actual custom-format backup produced with PostgreSQL 16.16 tools was restored using matching PostgreSQL 16.16 `pg_restore` into the isolated `finsight_restore_test_phase10` database. The restored database reported revision `0002_authentication`, **1,200 transactions**, and owner counts `user_001=416`, `user_002=407`, `user_003=377`, matching the primary database. The restore copy was subsequently removed after verification; the valid backup `backups/finsight-phase10-validation-v16.dump` was retained.

A separate backup created with PostgreSQL 18 tools was incompatible with the running PostgreSQL 16 server, was not used for the successful drill, and was removed. Always match client tools to the server major version; the backup utility can use `--docker-container finsight-db-1` to invoke the matching container tools. The primary database and its volume were not used as a restore target or modified.
