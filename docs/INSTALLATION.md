# Installation and Operation

## Requirements

- Python 3.10+.
- A terminal with permission to create a virtual environment.
- Network access only when dependencies need to be downloaded.
- Additional factory dependencies as documented by each factory.

V5.1's verification report notes that Windows testing was not completed. Treat Windows deployment as requiring local validation before production use.

## Windows installation

Open PowerShell in the project directory:

```powershell
.\install.cmd
```

Alternative:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Start the interactive CLI:

```powershell
.\.venv\Scripts\python.exe main.py
```

If the virtual environment path is not present, inspect the installer output before proceeding.

## Linux / macOS installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

## Install factory dependencies

A factory may declare dependencies separate from the root requirements.

Example:

```bash
python -m pip install -r factories/api_factory/requirements.txt
```

Use the same Python interpreter used to run `main.py`.

## Start the Dashboard

```bash
python main.py serve
```

Options:

```bash
python main.py serve --port 8765
python main.py serve --port 8765 --open
```

The server prints a URL containing a per-launch token. Open that exact URL. The token is part of the local session's access mechanism; do not share it.

Stop the server with `Ctrl+C`.

## Common CLI operations

```bash
python main.py --help
python main.py status
python main.py factories
python main.py factory api_factory
python main.py health api_factory
python main.py components
python main.py jobs
python main.py validate api_factory examples/spec.json
python main.py generate api_factory examples/spec.json
```

The command list can evolve. Use the checked-out version's `--help` output as the definitive reference.

## Run tests

```bash
python -m pytest tests -q
python -m pytest factories/api_factory/tests/test_factory.py -q
python -m pytest factories/agents_factory/tests_test.py -q
```

Run factory suites separately because both factories use a local package named `engine`.

## Troubleshooting

### A dependency is missing

Install the relevant requirements into the interpreter that runs the Harness:

```bash
python -m pip install -r factories/<factory_id>/requirements.txt
```

Then re-run the factory health check.

### A factory fails to start

Check:

1. Its manifest exists and is valid.
2. The manifest entry point points to the correct server module.
3. Required dependencies are installed.
4. The factory can start using the same interpreter as the Harness.
5. The factory's stderr/log output contains no import or startup error.

### JSON validation fails

- Confirm the JSON is syntactically valid.
- Confirm the selected factory is the intended factory.
- Compare the specification with the factory's examples and schema.
- Read the diagnostic cause and suggested root fix.
- Review any automatic patch before using the repaired specification.

### Dashboard authentication fails

Restart the Dashboard and open the newly printed URL. Each launch creates a new token. Do not reuse a stale URL.

### Output is not downloadable

The shared ZIP workflow applies only to jobs that write to the shared output directory. The current Demo Factory has legacy output behavior and may not produce a downloadable job archive.

## Production note

The V5.1 Dashboard is a local administration tool, not a production multi-user web service. Do not expose it to untrusted networks. Review [Security](SECURITY.md) before running third-party factories.
