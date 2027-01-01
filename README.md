# Universal JSON AI Harness

Extensible Python factory host. Factories are discovered from their manifests and invoked through JSON-RPC 2.0 over STDIO.

## Included factories
- `demo_factory`: V1 integration example.
- `api_factory` (V2): generates standalone FastAPI projects.
- `agents_factory` (V3): generates standalone Python AI-agent projects.

## Interfaces
- **V4 CLI** (`python main.py`): colored, numbered menu with sub-menus (status, factories, generate wizard, jobs, components, validate, rediscover, dashboard). Scriptable subcommands: `status`, `factories`, `factory ID`, `health ID`, `validate ID FILE`, `generate ID FILE`, `jobs`, `job JOB_ID`, `components`, `serve`. Put `--json` before the subcommand for machine-readable output; the exit code is non-zero on failure.
- **V5 Web Dashboard** (`python main.py serve [--port 8765] [--open]`): overview, factory health/details, JSON upload/paste/example, validate, generate, live job tracking, ZIP download of results. English/Arabic (RTL). No extra dependencies (standard-library server).

Both use `core/service.py` (`app.service`), the single place for job lifecycle and output policy. Generated projects are written only to `output/<factory_id>/<job_id>/`.

### Dashboard security
Binds to `127.0.0.1`. The URL printed at start carries a per-launch token in the `#fragment`; every API call requires it. Also: loopback Host-header check, 2 MB body limit, strict CSP, fixed static-file whitelist, server-chosen output paths. It is a local admin tool: running a factory executes local code, so do not expose it to a network.

## V3 Agents Factory
Templates:
- `basic_assistant`: chat agent using an OpenAI-compatible Chat Completions endpoint.
- `tool_agent`: chat agent with an explicit safe `/calc EXPRESSION` local command. It does not yet perform autonomous LLM tool calling.

Example specification: `factories/agents_factory/examples_basic_assistant.json`.

Generate through `HarnessApplication.call_factory("agents_factory", "factory.generate", {"specification": ..., "output_dir": ...})` or the matching JSON-RPC method. Generated projects do not import or require the Harness.

## Install / run
Python 3.10+ is required. On Windows run `install.cmd` or `install.ps1`; then `python main.py` (or `.venv\\Scripts\\python.exe main.py`).

Factory processes are executable code. Install only trusted factories. The JSON-RPC gateway is not a sandbox.

## Verification
Run test suites in separate invocations because the V2 and V3 factory implementations both have a local `engine` package name:
```bash
python -m pytest tests -q   # V1 core + V4 CLI + V5 dashboard (real factories)
python -m pytest factories/api_factory/tests/test_factory.py -q
python -m pytest factories/agents_factory/tests_test.py -q
```
