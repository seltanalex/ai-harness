# Architecture

## 1. System model

Universal AI Harness is a host application. It owns shared lifecycle and orchestration concerns, while factories own project-specific generation behavior.

The intended dependency direction is:

```text
CLI / Web Interface
        |
   HarnessService
        |
HarnessApplication
        |
Core registries, JSON engine, job manager
        |
 JSON-RPC Gateway (STDIO)
        |
   Independent Factories
        |
 Generated Projects
```

The interfaces should call the shared service rather than duplicating business rules. Factories should communicate with the host through the declared process protocol and manifest contract.

## 2. Core responsibilities

The V5.1 source contains these principal Core modules:

| Module | Responsibility |
|---|---|
| `application.py` | Application composition and command entry delegation |
| `configuration.py` | Runtime configuration loading |
| `manifest.py` | Factory manifest handling |
| `registry.py` | Factory discovery and registration |
| `json_engine.py` | JSON-related processing |
| `jsonrpc_gateway.py` | Factory process communication over JSON-RPC 2.0 STDIO |
| `dependency_manager.py` | Factory dependency installation/management |
| `job_manager.py` | Job state and persistence |
| `service.py` | Shared operations used by CLI and Dashboard |
| `diagnostics.py` | Root-cause diagnostic rules and safe specification patches |
| `errors.py` | Shared error types |

The exact public API of these modules should be taken from the source code and tests, not inferred from this overview.

## 3. Factory boundary

A factory is an independently packaged process that the Core discovers through a manifest. The gateway starts the declared entry point and exchanges JSON-RPC messages through standard input/output.

This provides process separation and a stable integration boundary. It is **not a security sandbox**: a factory process can generally access resources available to the operating-system account running the Harness.

## 4. Shared service layer

`core/service.py` provides the shared `HarnessService` used by both current interfaces. Its documented V5 responsibilities include:

- Harness status and factory listing/details.
- Factory health, templates, and examples.
- Specification validation and diagnosis.
- Job creation, tracking, and retrieval.
- Output handling and ZIP packaging.
- Automatic repair for supported validation cases.

The CLI and Dashboard should not implement separate versions of these policies.

## 5. JSON specifications

A project request is represented as structured JSON. The target factory validates the specification against its own contract and generates an output project.

The general flow is:

1. Select a factory.
2. Obtain its templates/examples.
3. Submit a JSON specification.
4. Validate the specification.
5. Optionally apply supported, explicit repair patches.
6. Generate a job.
7. Track job state.
8. Inspect or download generated output.

The exact schema is factory-specific. Do not assume one universal specification schema applies to every factory.

## 6. Current factories

### Demo Factory

A minimal integration example used to exercise factory discovery and invocation. Its legacy output behavior differs from the shared output policy, so job ZIP download is not guaranteed.

### API Factory V2

Generates standalone FastAPI projects. The V5.1 archive includes a FastAPI adapter, project schema, generator/validator engine, examples, and factory tests.

### Agents Factory V3

Generates standalone Python agent projects. Current templates use an OpenAI-compatible Chat Completions endpoint. The `tool_agent` template exposes a restricted arithmetic command; it is not an autonomous tool-use planner.

## 7. Extension design rules

New capabilities should follow these rules:

- Add factory-specific logic inside a factory.
- Keep Core interfaces stable and versioned.
- Define manifest and schema contracts before implementation.
- Declare runtime dependencies.
- Include health, validation, examples, and tests.
- Ensure generated output can be used independently where that is the factory's stated goal.
- Avoid hidden changes to Core configuration or global runtime state.

## 8. Future architecture topics

The following are design proposals, not V5.1 features:

- A stable, versioned REST API as a separate interface.
- A richer Component Registry with install/update/remove lifecycle.
- A unified extension model for Skills, Scripts, Libraries, and MCP servers.
- Host adapters for external agent environments.
- Permission scopes and process isolation for third-party factories.
- Signed packages, provenance metadata, and dependency lockfiles.
