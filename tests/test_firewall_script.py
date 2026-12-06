"""P3-5: firewall script present with UFW + DOCKER-USER controls."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_firewall_script_covers_plan_requirements():
    script = (ROOT / "deploy" / "firewall" / "apply-frontend-firewall.sh").read_text(
        encoding="utf-8"
    )
    rules = (ROOT / "deploy" / "firewall" / "docker-user.rules").read_text(encoding="utf-8")
    assert "ufw default deny incoming" in script
    assert "allow" in script and "SSH" in script
    assert "10.8.0.0/24" in script
    assert "port 80" in script
    assert "port 443" in script
    assert "DOCKER-USER" in script
    assert "nmap" in script
    assert "DOCKER-USER" in rules
    assert "--dports 80,443" in rules
