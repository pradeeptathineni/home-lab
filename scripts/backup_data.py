#!/usr/bin/env python3
"""back up stopped service data and prove that a snapshot can be restored"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path("/srv/home-lab")
TAG = "home-lab-data"


def _private(path: Path) -> bool:
    try:
        metadata = path.stat()
    except OSError:
        return False
    return (
        stat.S_ISREG(metadata.st_mode)
        and stat.S_IMODE(metadata.st_mode) == 0o600
        and (metadata.st_uid == os.getuid() or os.geteuid() == 0)
    )


def _remote_protocol(repository: str) -> bool:
    # a remote protocol is necessary, but the operator still must check the physical target
    return repository.startswith("sftp:") or repository.startswith("rest:https://")


def read_config(root: Path, allow_local: bool) -> tuple[dict[str, str], bool]:
    path = root / "secrets" / "backup.env"
    if not _private(path):
        raise RuntimeError("create owner-only /srv/home-lab/secrets/backup.env (mode 0600)")
    values: dict[str, str] = {}
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise RuntimeError("backup.env must contain simple KEY=value lines")
        key, value = line.split("=", 1)
        if key not in {"RESTIC_REPOSITORY", "RESTIC_PASSWORD_FILE"} or key in values:
            raise RuntimeError(
                "backup.env may contain each RESTIC_REPOSITORY and RESTIC_PASSWORD_FILE once"
            )
        values[key] = value
    repository = values.get("RESTIC_REPOSITORY", "")
    password = Path(values.get("RESTIC_PASSWORD_FILE", ""))
    if not repository or not password.is_absolute() or not _private(password):
        raise RuntimeError("backup.env needs a repository and an owner-only absolute password file")
    remote_protocol = _remote_protocol(repository)
    if not remote_protocol:
        if not allow_local:
            raise RuntimeError(
                "a local target needs --allow-local-repository; it cannot survive host loss"
            )
        local = Path(repository)
        if not local.is_absolute():
            raise RuntimeError("local restic repository must be an absolute path")
        if local.is_relative_to(root / "data") or local.is_relative_to(root / "secrets"):
            raise RuntimeError("backup target cannot be inside service data or secrets")
    environment = os.environ.copy()
    environment.pop("RESTIC_PASSWORD", None)
    environment.update(values)
    return environment, remote_protocol


def _restic(args: list[str], environment: dict[str, str], *, capture: bool = False) -> str:
    result = subprocess.run(
        ["restic", *args],
        env=environment,
        check=False,
        capture_output=capture,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(
            f"restic {args[0]} failed; a partial snapshot may exist; keep the target unchanged"
        )
    return result.stdout if capture else ""


def _snapshots(environment: dict[str, str]) -> list[dict[str, object]]:
    output = _restic(["snapshots", "--json", "--tag", TAG], environment, capture=True)
    snapshots = json.loads(output)
    if not isinstance(snapshots, list):
        raise RuntimeError("restic returned an invalid snapshot list")
    return snapshots


def _no_running_lab_containers() -> None:
    result = subprocess.run(
        ["docker", "ps", "-q", "--filter", "label=com.docker.compose.project=home-lab"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError("cannot prove that lab containers are stopped")
    if result.stdout.strip():
        raise RuntimeError("stop every lab profile before backing up live service data")


def _receipt(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        os.fchmod(descriptor, 0o600)
        if os.geteuid() == 0:
            owner = path.parent.parent.stat()
            os.fchown(descriptor, owner.st_uid, owner.st_gid)
        with os.fdopen(descriptor, "w") as stream:
            json.dump(payload, stream, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def execute(operation: str, root: Path = ROOT, *, allow_local: bool = False) -> int:
    environment, remote_protocol = read_config(root, allow_local)
    if operation == "data-init":
        _restic(["init"], environment)
        print("restic repository initialized; its location and password are your responsibility")
        return 0
    if operation == "data-check":
        _restic(["check"], environment)
        print("restic repository metadata checked")
        return 0
    if operation == "data":
        _no_running_lab_containers()
        # a typo must not silently create a new empty backup destination
        _snapshots(environment)
        sources = [root / "data", root / "secrets" / "runtime.env"]
        if not all(path.exists() for path in sources):
            raise RuntimeError("service data or runtime.env is missing")
        _restic(["backup", "--tag", TAG, *(str(path) for path in sources)], environment)
        _restic(["check"], environment)
        latest = max(_snapshots(environment), key=lambda item: str(item["time"]))
        _receipt(
            root / "logs" / "last-data-backup.json",
            {
                "checked_at": time.time(),
                "snapshot_id": latest["id"],
                "remote_protocol": remote_protocol,
            },
        )
        print(f"service data backed up and checked: {str(latest['id'])[:8]}")
        return 0
    if operation == "data-restore-test":
        snapshots = _snapshots(environment)
        if not snapshots:
            raise RuntimeError("there is no service-data snapshot to restore")
        latest = max(snapshots, key=lambda item: str(item["time"]))
        scratch = Path(tempfile.mkdtemp(prefix="restore-test-", dir=root / "backups"))
        try:
            _restic(["restore", str(latest["id"]), "--target", str(scratch)], environment)
            restored = scratch / str(root).lstrip("/")
            if (
                not (restored / "data").is_dir()
                or not (restored / "secrets" / "runtime.env").is_file()
            ):
                raise RuntimeError("restore did not contain service data and runtime.env")
            _receipt(
                root / "logs" / "last-data-restore-test.json",
                {"tested_at": time.time(), "snapshot_id": latest["id"]},
            )
        except Exception:
            print(f"restore test failed; scratch kept at {scratch}", file=sys.stderr)
            raise
        shutil.rmtree(scratch)
        print(f"service-data snapshot restored to scratch and verified: {str(latest['id'])[:8]}")
        return 0
    raise ValueError(f"unknown backup operation: {operation}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "operation", choices=("data-init", "data", "data-check", "data-restore-test")
    )
    parser.add_argument("--allow-local-repository", action="store_true")
    args = parser.parse_args(argv)
    try:
        return execute(args.operation, allow_local=args.allow_local_repository)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"backup: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
