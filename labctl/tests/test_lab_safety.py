from __future__ import annotations

import json
import os
import shutil
import subprocess

import pytest

from labctl.audit import boundary
from scripts import audit_guest, backup_data
from scripts.check_compose_policy import violations


def test_compose_policy_rejects_public_port_host_access_and_privilege() -> None:
    model = {
        "services": {
            "bad": {
                "privileged": True,
                "pid": "host",
                "volumes": [{"source": "/var/run/docker.sock"}],
                "ports": [
                    {"host_ip": "0.0.0.0", "target": 8080, "published": "8080", "protocol": "tcp"}
                ],
            }
        }
    }
    issues = violations(model)
    assert len(issues) == 5
    assert any("published port" in issue for issue in issues)


def test_lima_boundary_requires_read_only_mount_and_forwarding_block() -> None:
    node = {
        "config": {
            "mounts": [{"writable": False}],
            "portForwards": [
                {"hostIP": "127.0.0.1", "hostPort": 8080, "guestPort": 8080},
                {"guestIP": "0.0.0.0", "ignore": True},
            ],
        }
    }
    assert all(status == "pass" for status, _, _ in boundary(node))
    node["config"]["mounts"][0]["writable"] = True
    node["config"]["portForwards"].pop()
    assert all(status == "fail" for status, _, _ in boundary(node))


def test_guest_audit_detects_a_privileged_container_and_public_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inspected = [
        {
            "Config": {"Labels": {"com.docker.compose.service": "caddy"}},
            "State": {"Running": True, "Health": {"Status": "healthy"}},
            "HostConfig": {"Privileged": True},
            "Mounts": [],
            "NetworkSettings": {
                "Ports": {"8080/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}]},
                "Networks": {},
            },
        }
    ]

    def fake_command(args: list[str]) -> subprocess.CompletedProcess[str]:
        output = "id\n" if args[1] == "ps" else json.dumps(inspected)
        return subprocess.CompletedProcess(args, 0, output, "")

    monkeypatch.setattr(audit_guest, "command", fake_command)
    checks, states = audit_guest._containers()
    assert states["caddy"] == (1, 1)
    assert any("privileged" in item["detail"] for item in checks)
    assert any("0.0.0.0:8080" in item["detail"] for item in checks)


def test_guest_audit_reports_a_stopped_core_service(monkeypatch: pytest.MonkeyPatch) -> None:
    inspected = [
        {
            "Config": {"Labels": {"com.docker.compose.service": "caddy"}},
            "State": {"Running": False},
            "HostConfig": {"Privileged": False},
            "Mounts": [],
            "NetworkSettings": {"Ports": {}, "Networks": {}},
        }
    ]

    def fake_command(args: list[str]) -> subprocess.CompletedProcess[str]:
        output = "id\n" if args[1] == "ps" else json.dumps(inspected)
        return subprocess.CompletedProcess(args, 0, output, "")

    monkeypatch.setattr(audit_guest, "command", fake_command)
    checks, states = audit_guest._containers()
    assert not states
    assert any(item["name"] == "core" and item["status"] == "fail" for item in checks)


def test_service_backup_requires_private_config_and_explicit_local_acknowledgment(tmp_path) -> None:
    secrets = tmp_path / "secrets"
    secrets.mkdir(mode=0o700)
    password = secrets / "restic-password"
    password.write_text("a long random test password\n")
    password.chmod(0o600)
    config = secrets / "backup.env"
    config.write_text(
        f"RESTIC_REPOSITORY={tmp_path / 'backups' / 'test-repo'}\nRESTIC_PASSWORD_FILE={password}\n"
    )
    config.chmod(0o644)
    with pytest.raises(RuntimeError, match="owner-only"):
        backup_data.read_config(tmp_path, allow_local=True)
    config.chmod(0o600)
    with pytest.raises(RuntimeError, match="allow-local-repository"):
        backup_data.read_config(tmp_path, allow_local=False)
    environment, remote_protocol = backup_data.read_config(tmp_path, allow_local=True)
    assert not remote_protocol
    assert environment["RESTIC_PASSWORD_FILE"] == str(password)


@pytest.mark.skipif(shutil.which("restic") is None, reason="restic is not installed")
def test_stopped_service_data_can_be_backed_up_and_restored(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("data", "secrets", "backups", "logs"):
        (tmp_path / name).mkdir(mode=0o700)
    (tmp_path / "data" / "note.txt").write_text("recover this\n")
    runtime = tmp_path / "secrets" / "runtime.env"
    runtime.write_text("SECRET=disposable-test\n")
    runtime.chmod(0o600)
    password = tmp_path / "secrets" / "password"
    password.write_text("disposable-test-password\n")
    password.chmod(0o600)
    config = tmp_path / "secrets" / "backup.env"
    config.write_text(
        f"RESTIC_REPOSITORY={tmp_path / 'backups' / 'repository'}\n"
        f"RESTIC_PASSWORD_FILE={password}\n"
    )
    config.chmod(0o600)
    monkeypatch.setattr(backup_data, "_no_running_lab_containers", lambda: None)
    assert backup_data.execute("data-init", tmp_path, allow_local=True) == 0
    assert backup_data.execute("data", tmp_path, allow_local=True) == 0
    assert backup_data.execute("data-restore-test", tmp_path, allow_local=True) == 0
    receipt = json.loads((tmp_path / "logs" / "last-data-backup.json").read_text())
    assert not receipt["remote_protocol"]
    assert os.listdir(tmp_path / "backups") == ["repository"]
