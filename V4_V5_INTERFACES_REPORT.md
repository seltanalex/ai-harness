# V4 CLI + V5 Web Dashboard - Report

## Added
- `core/service.py` (`HarnessService`, available as `app.service`): one shared layer for status, factory details/health/templates/examples, validation, job lifecycle (queued -> running -> succeeded/failed), output policy and ZIP packaging. CLI and Dashboard both use it; the V6 REST API should too.
- `interfaces/cli/` (V4): `ui.py` (rich with plain fallback, numbered prompts), `menu.py` (menu, sub-menus, generate wizard), `commands.py` (argparse subcommands, `--json`, exit codes). Ends cleanly on EOF / Ctrl+C. Fixes the literal `\n` display bug of the V1 menu.
- `interfaces/web/` (V5): `server.py` (stdlib `ThreadingHTTPServer`) and `static/` (index.html, app.js, style.css). English/Arabic with RTL.
- `tests/test_interfaces.py`: 13 tests.

## Small edits to existing Core files (backward compatible)
| File | Change | Why |
|---|---|---|
| `core/job_manager.py` | atomic write (tmp + `os.replace`) | the dashboard polls jobs while workers write them |
| `core/jsonrpc_gateway.py` | `python`/`python3` in a manifest -> `sys.executable` | factories run in the same venv as the Core |
| `core/application.py` | creates `service`; `run(argv)` delegates to the CLI | entry point |
| `core/configuration.py`, `config.json` | version 0.5.0; new `web` section | dashboard settings |
| `main.py` | passes `sys.argv` | subcommands |

Factories (`factories/*`) were not modified.

## Behaviour notes
- `demo_factory` ignores `output_dir` (V1 behaviour) and writes into its own folder, so its jobs cannot be downloaded as ZIP.
- A job left `queued`/`running` by a previous process is shown as `interrupted`.
- Specs are sent to factories as both `specification` and `input`, so the V1 demo factory keeps working.

## Verification performed
- `tests/` (V1 core + V4 + V5): 16 passed. API Factory tests: 4 passed. Agents Factory tests: 5 passed.
- Real server run: 401 without token; API Factory job generated over HTTP; Agents Factory job generated from the browser UI; ZIP download tested.
- Chromium run of the dashboard in English and Arabic: no console errors; token removed from the address bar after load. One rendering bug in the detail panels was found and fixed during this run.

## Not done / limits
- No user accounts; the token is per launch. Not for network exposure.
- No cancel/delete job; no push updates (polling every 1.5 s while jobs are active).
- Not tested on Windows.
- V6 (REST API with auth) and V7 (dynamic ecosystem) not started. The dashboard's `/api/*` routes are internal and may change when V6 defines the stable API.
