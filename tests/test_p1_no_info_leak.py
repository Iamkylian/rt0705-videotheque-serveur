"""P1-1 guards: handlers must not render str(exc) / internal URLs."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_api_errors_does_not_pass_str_exc_to_templates():
    src = (ROOT / "app" / "api_errors.py").read_text(encoding="utf-8")
    assert "message=str(exc)" not in src
    assert "Service momentanément indisponible" in src


def test_statut_route_is_admin_only_and_hides_api_base_url():
    init_src = (ROOT / "app" / "__init__.py").read_text(encoding="utf-8")
    template = (ROOT / "app" / "templates" / "index.html").read_text(encoding="utf-8")
    assert "@admin_required" in init_src
    assert 'api_base_url=app.config["API_BASE_URL"]' not in init_src
    assert "API_BASE_URL" not in template
