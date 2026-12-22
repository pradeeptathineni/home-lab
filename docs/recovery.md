# Recovery

Synchronization is not backup. A VM snapshot is not backup. RAID is not
backup. Replication also reproduces deletions and corrupt data.

Restic is used only when `RESTIC_REPOSITORY` and its credentials are explicitly
configured. `labctl backup restore-test` restores a known fixture into a new
temporary directory, compares its checksum, reports the proof, and removes the
scratch directory only after success.

A repository on the same Mac can prove the commands and checksum behavior. It
does not survive loss of the Mac and must not be described as resilient.

The 2026-09-30 development proof initialized a repository outside this Git
tree, created a fixture snapshot, passed `restic check`, restored to a new
scratch directory, and matched SHA-256
`6696c702f1b5e1ba326d3fe99023f082ddd2070bcb2985147d10bbf87727c231`.
That result validates mechanics only.

```console
RESTIC_REPOSITORY=/explicit/target RESTIC_PASSWORD_FILE=/private/file \
  ./bin/labctl backup create
RESTIC_REPOSITORY=/explicit/target RESTIC_PASSWORD_FILE=/private/file \
  ./bin/labctl backup check
RESTIC_REPOSITORY=/explicit/local-test RESTIC_PASSWORD_FILE=/private/file \
  ./bin/labctl backup restore-test --allow-local-repository
```

Service-specific quiesce/export steps are required before databases become
important. Copying a live database file is not accepted as a restore strategy.

## Back up actual service data

`labctl backup data` copies `/srv/home-lab/data` and the private runtime env
into a restic snapshot. It refuses to run while **any** lab container is
running. This is a deliberate cold backup: databases cannot change midway
through the copy. It checks the repository after writing and records a receipt.
It never initializes a mistyped target automatically.

First arrange an independent SFTP target and verify SSH **as guest root** from
inside the VM, because the backup command runs as root to read service-owned
files. Pin and check the target's SSH host key before trusting the connection.
Then create the following owner-only files in the VM. Store a recovery copy of
the password somewhere other than this Mac.

```console
umask 077
openssl rand -hex 32 > /srv/home-lab/secrets/restic-password
cat > /srv/home-lab/secrets/backup.env <<'EOF'
RESTIC_REPOSITORY=sftp:backup@example-host:/srv/restic/home-lab
RESTIC_PASSWORD_FILE=/srv/home-lab/secrets/restic-password
EOF
chmod 600 /srv/home-lab/secrets/backup.env /srv/home-lab/secrets/restic-password
```

From the Mac, initialize the target once, stop every active lab profile, and
check `status` before the backup. Restart only the profiles I actually want.

```console
./bin/labctl backup data-init
./bin/labctl stop observability-full
./bin/labctl stop core
./bin/labctl status
./bin/labctl backup data
./bin/labctl backup data-restore-test
./bin/labctl deploy core
./bin/labctl deploy observability-full
```

If AI, knowledge, or network-lab is active, stop those too. `data-restore-test`
restores the newest service-data snapshot into fresh scratch space, checks that
the data tree and runtime env exist, then removes scratch only on success. It
needs enough free disk for the restore. A failed test preserves scratch for
inspection. Afterward, start each application and prove a real record can be
read; the scratch test alone cannot prove application-level recovery.

For a disposable same-VM mechanics test, use a local repository with
`--allow-local-repository` on each `backup data-*` command. Its receipt is
marked local and the audit still fails the off-host protection check.

The disposable sandbox has no recovery promise. `labctl sandbox destroy --yes`
deletes that VM intentionally; recreate it from `infra/lima/sandbox.yaml` and
rerun verification. Evidence worth retaining belongs in reviewed, sanitized
records—not in sandbox disk state.
