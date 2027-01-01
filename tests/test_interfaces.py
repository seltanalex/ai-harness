"""V4 (CLI) and V5 (Web Dashboard) tests. They use the real factories through the real JSON-RPC gateway."""
import io
import json
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pytest
from rich.console import Console

from core.application import HarnessApplication
from core.service import ServiceError
from interfaces.cli import commands, menu
from interfaces.cli.ui import UI
from interfaces.web.server import create_server

REAL_ROOT = Path(__file__).resolve().parents[1]
AGENT_EXAMPLE = REAL_ROOT / "factories" / "agents_factory" / "examples_basic_assistant.json"


@pytest.fixture()
def app(tmp_path):
    (tmp_path / "config.json").write_text(json.dumps({
        "paths": {"factories": str(REAL_ROOT / "factories"), "components": str(tmp_path / "components"),
                  "jobs": str(tmp_path / "jobs"), "output": str(tmp_path / "output"),
                  "data": str(tmp_path / "data"), "logs": str(tmp_path / "logs")}}), encoding="utf-8")
    application = HarnessApplication(tmp_path)
    yield application
    application.service.close()


def make_ui(*answers):
    it = iter(answers)
    buf = io.StringIO()
    ui = UI(input_fn=lambda prompt: next(it), console=Console(file=buf, width=120, force_terminal=False), clear=False)
    return ui, buf


# ------------------------------------------------------------------ service
def test_service_generates_inside_output_root(app):
    spec = json.loads(AGENT_EXAMPLE.read_text(encoding="utf-8"))
    job = app.service.generate("agents_factory", spec)
    assert job["status"] == "succeeded", job
    out = Path(job["output_dir"]).resolve()
    assert app.service.output_root().resolve() in out.parents
    assert (out / "agent.json").exists()


def test_service_rejects_invalid_spec_and_bad_ids(app):
    with pytest.raises(ServiceError):
        app.service.generate("agents_factory", {"project": {"id": "X"}})
    with pytest.raises(ServiceError):
        app.service.get_job("../../etc/passwd")
    with pytest.raises(ServiceError):
        app.service.examples("no_such_factory")


def test_zip_refuses_paths_outside_output(app, tmp_path):
    job = app.jobs.create("agents_factory", {"specification": {}})
    app.jobs.update(job["job_id"], status="succeeded", result={"output_dir": str(tmp_path)})
    with pytest.raises(ServiceError):
        app.service.job_zip(job["job_id"])


def test_orphaned_running_job_is_reported_interrupted(app):
    job = app.jobs.create("agents_factory", {"specification": {}})
    app.jobs.update(job["job_id"], status="running")
    assert app.service.get_job(job["job_id"])["status"] == "interrupted"


# ---------------------------------------------------------------------- CLI
def test_cli_subcommands(app, capsys):
    ui, buf = make_ui()
    assert commands.main(app, ["factories"], ui) == 0
    assert "agents_factory" in buf.getvalue()
    assert commands.main(app, ["health", "agents_factory"], ui) == 0
    assert commands.main(app, ["validate", "agents_factory", str(AGENT_EXAMPLE)], ui) == 0
    assert commands.main(app, ["--json", "generate", "agents_factory", str(AGENT_EXAMPLE)], ui) == 0
    job = json.loads(capsys.readouterr().out)
    assert job["status"] == "succeeded" and job["factory_id"] == "agents_factory"
    assert commands.main(app, ["jobs"], ui) == 0
    assert "succeeded" in buf.getvalue()


def test_cli_json_output_and_errors(app, capsys):
    ui, _ = make_ui()
    assert commands.main(app, ["--json", "status"], ui) == 0
    assert json.loads(capsys.readouterr().out)["core"]["version"]
    assert commands.main(app, ["health", "nope"], ui) == 1
    assert commands.main(app, ["validate", "agents_factory", "missing.json"], ui) == 1


def test_cli_menu_generate_wizard_and_exit(app):
    # main menu: 3 = Generate, factory 1 (agents_factory), source 1 (first example), confirm default, Enter, 0 = exit
    ui, buf = make_ui("3", "1", "1", "", "", "", "0")
    assert menu.run_menu(app, ui) == 0
    out = buf.getvalue()
    assert "succeeded" in out and "Goodbye" in out
    assert len(app.service.list_jobs()) == 1


def test_cli_menu_eof_exits_cleanly(app):
    ui, _ = make_ui()  # no answers: input raises StopIteration -> treat as failure
    ui.input_fn = lambda prompt: (_ for _ in ()).throw(EOFError())
    assert menu.run_menu(app, ui) == 0


# ---------------------------------------------------------------------- web
class Client:
    def __init__(self, server, token):
        self.base = f"http://127.0.0.1:{server.server_address[1]}"
        self.token = token

    def call(self, method, path, body=None, headers=None, raw=None, token=True):
        h = {"X-Harness-Token": self.token} if token else {}
        data = raw
        if body is not None:
            data = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(), dict(e.headers)


@pytest.fixture()
def web(app):
    server = create_server(app, "127.0.0.1", 0, token="test-token")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield Client(server, "test-token"), server
    server.shutdown()
    server.server_close()


def test_web_static_and_security_headers(web):
    client, _ = web
    status, body, headers = client.call("GET", "/", token=False)
    assert status == 200 and b"Universal JSON AI Harness" in body
    assert "script-src 'self'" in headers["Content-Security-Policy"]
    assert client.call("GET", "/app.js", token=False)[0] == 200
    assert client.call("GET", "/server.py", token=False)[0] == 404
    assert client.call("GET", "/../core/application.py", token=False)[0] in (404, 400)


def test_web_requires_token_and_valid_host(web):
    client, _ = web
    assert client.call("GET", "/api/status", token=False)[0] == 401
    assert client.call("GET", "/api/status", headers={"X-Harness-Token": "wrong"})[0] == 401
    assert client.call("GET", "/api/status", headers={"Host": "evil.example.com"})[0] == 403
    assert client.call("GET", "/api/status")[0] == 200


def test_web_full_generate_flow_and_download(web):
    client, _ = web
    status, body, _ = client.call("GET", "/api/factories")
    assert {f["id"] for f in json.loads(body)["factories"]} >= {"agents_factory", "api_factory"}
    example = json.loads(client.call("GET", "/api/factories/agents_factory/examples")[1])["examples"][0]["content"]

    status, body, _ = client.call("POST", "/api/validate", {"factory_id": "agents_factory", "specification": example})
    assert status == 200 and json.loads(body)["valid"] is True

    status, body, _ = client.call("POST", "/api/generate", {"factory_id": "agents_factory", "specification": example})
    assert status == 202
    job_id = json.loads(body)["job_id"]
    for _ in range(100):
        job = json.loads(client.call("GET", f"/api/jobs/{job_id}")[1])
        if job["status"] in ("succeeded", "failed"):
            break
        time.sleep(0.1)
    assert job["status"] == "succeeded", job

    status, data, headers = client.call("GET", f"/api/jobs/{job_id}/download")
    assert status == 200 and headers["Content-Type"] == "application/zip"
    assert "agent.json" in zipfile.ZipFile(io.BytesIO(data)).namelist()


def test_web_accepts_raw_json_text_and_reports_invalid_specs(web):
    client, _ = web
    status, body, _ = client.call("POST", "/api/validate", {"factory_id": "agents_factory", "specification": "{not json"})
    assert status == 400 and "Invalid JSON" in json.loads(body)["error"]
    status, body, _ = client.call("POST", "/api/generate", {"factory_id": "agents_factory", "specification": {"project": {}}})
    assert status == 400 and "invalid" in json.loads(body)["error"].lower()


def test_web_input_limits_and_routing(web):
    client, server = web
    assert client.call("POST", "/api/validate", raw=b"x", headers={"Content-Type": "text/plain"})[0] == 400
    # Declare an oversized body without sending it: the server must refuse based on the header alone.
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
    conn.putrequest("POST", "/api/validate")
    conn.putheader("X-Harness-Token", client.token)
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", str(server.max_body + 10))
    conn.endheaders()
    assert conn.getresponse().status == 413
    conn.close()
    assert client.call("GET", "/api/nothing")[0] == 404
    assert client.call("GET", "/api/validate")[0] == 405
    assert client.call("GET", "/api/jobs/..%2f..%2fetc")[0] == 404
    assert client.call("GET", "/api/factories/nope")[0] == 400
