"""Regression tests: web spec parsing and factory dependency handling."""
import pytest

from core.dependency_manager import DependencyManager
from core.errors import HarnessError
from core.service import HarnessService, ServiceError


def test_web_text_is_never_read_as_a_path(tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text('{"a": 1}', encoding="utf-8")
    service = HarnessService(app=None)
    with pytest.raises(ServiceError):
        service.parse_json_text(str(spec))


def test_long_json_text_parses():
    text = '{"name": "' + "x" * 1000 + '"}'
    assert HarnessService(app=None).parse_json_text(text)["name"] == "x" * 1000


def test_requirement_with_version_range_is_detected():
    result = DependencyManager().check({"dependencies": {"packages": ["pytest>=1,<999"]}})
    assert result["status"] == "ok"


@pytest.mark.parametrize("bad", ["--index-url=x", "pkg @ https://example.com/p.whl", "./local"])
def test_install_rejects_options_urls_and_paths(bad):
    with pytest.raises(HarnessError):
        DependencyManager().install({"dependencies": {"packages": [bad]}})
