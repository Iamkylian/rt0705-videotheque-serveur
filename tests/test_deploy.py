"""P4-2 / P4-3: GHCR deploy script + compose profiles."""

from __future__ import annotations

from pathlib import Path

from app.config import short_version

ROOT = Path(__file__).resolve().parents[1]


def test_dev_compose_builds_and_mounts_app():
    compose = (ROOT / "docker-compose.dev.yml").read_text(encoding="utf-8")
    assert "build:" in compose
    assert "target: runtime" in compose
    assert "GIT_SHA" in compose
    assert "./app:/app/app" in compose
    assert "./certs:/app/certs:ro" in compose
    assert "flask_sessions" in compose


def test_deploy_script_pulls_and_checks_health_version():
    script = (ROOT / "scripts" / "deploy.sh").read_text(encoding="utf-8")
    assert "docker login" not in script
    assert "ghcr.io/iamkylian/rt0705-videotheque-serveur" in script
    assert "--rollback" in script
    assert ".deployed_tag" in script
    assert ".previous_tag" in script
    assert "certs/lab-ca.crt" in script
    assert "https://127.0.0.1/health" in script
    assert "pull web" in script
    assert "version" in script
    assert "--cacert" in script
    assert "-k" not in script
    assert "fsSk" not in script
    assert "insecure" not in script.lower()


def test_deploy_script_pins_real_sha_never_latest():
    """latest is a floating tag — .deployed_tag must store GIT_SHA from the container."""
    script = (ROOT / "scripts" / "deploy.sh").read_text(encoding="utf-8")
    assert "resolve_running_git_sha" in script
    assert "GIT_SHA=" in script
    assert "docker inspect rt0705-web" in script
    # Pin from container, not from the pull argument (which may be "latest").
    assert 'remember_tags "${pinned}"' in script
    assert 'remember_tags "${tag}"' not in script
    # Explicit guard: never write the floating label.
    assert '"latest"' in script  # allowed as pull tag / rollback refusal checks
    assert "il faut le SHA réel" in script or "SHA réel" in script
    assert "étiquette mobile" in script
    assert "identique à .deployed_tag" in script


def test_short_version_is_seven_chars_for_full_sha():
    sha = "abcdef1234567890deadbeef"
    assert short_version(sha) == "abcdef1"
    assert len(short_version(sha)) == 7


def test_gitignore_keeps_deploy_state_local():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".deployed_tag" in ignore
    assert ".previous_tag" in ignore
