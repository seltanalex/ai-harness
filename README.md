# Universal AI Harness

**A modular, JSON-driven factory host for generating standalone software projects and AI-agent applications.**

Universal AI Harness provides a local execution environment where independently packaged factories can be discovered, validated, invoked, and monitored through a shared Core. The goal is to make the system extensible: new factories should integrate through declared manifests and stable interfaces rather than requiring project-specific changes throughout the Core.

> **Project status:** V5.1 development snapshot. This repository contains a working Core, CLI, local Web Dashboard, and three example factories. Some capabilities described in the roadmap are not implemented yet. See [Project Status](docs/ROADMAP.md).

**[Live preview](https://ai-harness-six.vercel.app)**: a static page of screenshots. The dashboard itself runs only on your own machine.

## Screenshots

**Overview: factory and job counts**

![Overview: factory and job counts](docs/images/overview.png)

**Installed factories**

![Installed factories](docs/images/factories.png)

**Generate a project from a JSON specification**

![Generate a project from a JSON specification](docs/images/generate.png)

**Command-line menu**

![Command-line menu](docs/images/cli-menu.png)

**Starting the local dashboard**

![Starting the local dashboard](docs/images/cli-server.png)

## Why Universal AI Harness?

Software-generation workflows often become tightly coupled to one generator, one user interface, or one project type. Universal AI Harness separates the host from the factories that perform specific work.

- **One Core, multiple factories:** the Core discovers and invokes factory processes through a common JSON-RPC 2.0 interface.
- **Manifest-driven integration:** factories declare their identity, entry point, capabilities, and dependencies.
- **Multiple operator interfaces:** use the CLI or the local Web Dashboard.
- **Structured generation:** factories accept JSON specifications, validate them, and produce independent output projects.
- **Operational visibility:** jobs, factory health, validation results, and diagnostics are exposed through the shared service layer.
- **Local-first execution:** the current dashboard is designed for local administration and does not require a separate web framework.

## Architecture at a glance

```text
                 Human / Automation
                         |
              +----------+----------+
              |                     |
           CLI V4              Web Dashboard V5
              |                     |
              +----------+----------+
                         |
                  Harness Service
                         |
                Harness Application
                         |
       +-----------------+------------------+
       |                 |                  |
   JSON Engine      Factory Registry   Job Manager
       |                 |                  |
       +-----------------+------------------+
                         |
                  JSON-RPC Gateway
                    (STDIO)
                         |
          +--------------+--------------+
          |              |              |
       Demo Factory   API Factory   Agents Factory
          |              |              |
          +--------------+--------------+
                         |
              Generated project outputs
```

The diagram describes the current V5.1 architecture at a conceptual level. It is not a promise that every future module or adapter already exists.

## Included capabilities

| Area | Current implementation |
|---|---|
| Core | Application, configuration, manifest handling, factory registry, dependency manager, JSON engine, JSON-RPC gateway, job manager, service layer, diagnostics |
| Factory integration | Manifest-based discovery and JSON-RPC 2.0 over STDIO |
| Demo Factory | Example factory used for integration and compatibility checks |
| API Factory V2 | Generates standalone FastAPI project structures |
| Agents Factory V3 | Generates standalone Python agent projects from two templates |
| CLI V4 | Interactive numbered menu and scriptable subcommands |
| Web Dashboard V5 | Local browser UI, English/Arabic interface, validation, generation, job tracking, diagnostics, ZIP download |
| Diagnostics | Root-cause explanations and safe specification patches for supported cases |

### Current Agents Factory templates

- `basic_assistant`: command-line assistant using an OpenAI-compatible Chat Completions endpoint.
- `tool_agent`: assistant with an explicit, restricted `/calc EXPRESSION` command.

The `tool_agent` template does **not** currently implement autonomous LLM tool planning or dispatch.

## Requirements

- Python 3.10 or newer.
- Windows: use `install.cmd` or `install.ps1`.
- Linux/macOS: create a virtual environment and install the dependencies listed in `requirements.txt`.
- Factory-specific dependencies may need to be installed separately into the same Python environment used by the Harness.

Python version and operating-system support should be verified against the current release before production deployment. The V5.1 verification report specifically notes that Windows testing was not completed.

## Installation

### Windows

From the project root:

```powershell
.\install.cmd
```

Or:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Then start the CLI:

```powershell
.\.venv\Scripts\python.exe main.py
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If a factory reports missing dependencies, install that factory's requirements into the Harness environment. For example:

```bash
python -m pip install -r factories/api_factory/requirements.txt
```

Use the same interpreter to install dependencies and run the Harness. Installing a package into a different Python environment will not make it available to the running factory.

## Run the Web Dashboard

```bash
python main.py serve
```

Optional arguments:

```bash
python main.py serve --port 8765
python main.py serve --port 8765 --open
```

Open the exact URL printed by the process. The URL contains a per-launch access token in its fragment. Keep it private.

**Security warning:** the dashboard is a local administration interface. A factory is executable local code, not a sandboxed plugin. Do not expose the dashboard to the public internet or an untrusted network. Read [Security](docs/SECURITY.md).

## CLI commands

Start the interactive menu:

```bash
python main.py
```

Scriptable commands:

```bash
python main.py status
python main.py factories
python main.py factory demo_factory
python main.py health api_factory
python main.py components
python main.py jobs
python main.py job JOB_ID
python main.py validate api_factory path/to/spec.json
python main.py generate api_factory path/to/spec.json
python main.py validate api_factory path/to/spec.json --fix
python main.py install-deps api_factory
python main.py serve
```

For machine-readable output, put `--json` before the subcommand:

```bash
python main.py --json factories
python main.py --json status
```

Check `python main.py --help` for the exact command options supported by the checked-out version.

## Generate a project

1. Select a factory.
2. Review its available templates and examples.
3. Prepare a JSON specification that matches that factory's schema.
4. Validate the specification.
5. Generate the project.
6. Review the job result and inspect the generated output.

The Web Dashboard provides a browser-based workflow for JSON input, validation, generation, job tracking, and downloading supported job outputs as ZIP archives.

Generated projects are written under:

```text
output/<factory_id>/<job_id>/
```

Factory-specific behavior may differ. The current `demo_factory` retains legacy behavior and may write to its own directory rather than the shared job output directory; its outputs are therefore not guaranteed to be downloadable as job ZIP files.

## Verification

Run the test suites separately:

```bash
python -m pytest tests -q
python -m pytest factories/api_factory/tests/test_factory.py -q
python -m pytest factories/agents_factory/tests_test.py -q
```

The factory test suites are intentionally run in separate invocations because the API and Agents factories each contain a local Python package named `engine`.

Passing tests are not a substitute for reviewing generated projects, dependency security, or deployment configuration.

## Repository structure

```text
.
├── core/                       # Core runtime and shared services
├── factories/
│   ├── demo_factory/           # Integration example
│   ├── api_factory/            # FastAPI project generator
│   └── agents_factory/         # Python AI-agent project generator
├── interfaces/
│   ├── cli/                    # CLI interface
│   └── web/                    # Local dashboard and static assets
├── schemas/                    # Core manifest schemas
├── tests/                      # Core and interface tests
├── components/                 # Reserved component directory
├── jobs/                       # Runtime job data
├── output/                     # Generated projects
├── data/                       # Runtime data
├── logs/                       # Runtime logs
├── config.json
├── main.py
├── install.cmd
├── install.ps1
└── requirements.txt
```

## Documentation

- [Documentation index](docs/README.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Installation and operation](docs/INSTALLATION.md)
- [Factories and manifests](docs/FACTORIES.md)
- [Dashboard and CLI](docs/INTERFACES.md)
- [Security policy](docs/SECURITY.md)
- [Roadmap and current limitations](docs/ROADMAP.md)
- [Contributing](CONTRIBUTING.md)

## Design principles

1. **Core stability:** factory-specific behavior belongs in factories, not in the Core.
2. **Manifest-first discovery:** integrations should be declared and validated.
3. **Explicit contracts:** JSON schemas and JSON-RPC methods define boundaries.
4. **Standalone outputs:** generated projects should not require the Harness at runtime unless a factory explicitly documents otherwise.
5. **Safe failure:** validation and diagnostics should explain errors rather than silently suppressing them.
6. **Incremental evolution:** future features must preserve backward compatibility or document migration paths.

## Roadmap

Planned areas include a stable external REST API, richer component/skill/script/library management, factory lifecycle controls, improved isolation, and a dynamic extension ecosystem. These are roadmap items, not current V5.1 guarantees. See [ROADMAP.md](docs/ROADMAP.md).

## License

This project is licensed under **Apache-2.0**. See [LICENSE](LICENSE).

## Acknowledgements

Universal AI Harness is built around modular software-generation concepts and open integration standards. Third-party tools, libraries, templates, and generated outputs remain subject to their own licenses and terms.
