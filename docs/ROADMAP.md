# Project Status and Roadmap

This document distinguishes V5.1 implementation from future proposals.

## Current V5.1 baseline

| Area | Status | Notes |
|---|---|---|
| Core application and registry | Implemented | Manifest-based factory discovery |
| JSON-RPC STDIO gateway | Implemented | Factory process integration |
| Job manager and shared service | Implemented | Used by CLI and Dashboard |
| Diagnostics | Implemented | Rule-based diagnostics and bounded specification patches |
| Demo Factory | Included | Legacy output behavior |
| API Factory V2 | Included | FastAPI project generation |
| Agents Factory V3 | Included | Two templates; no autonomous tool planning |
| CLI V4 | Included | Interactive and scriptable interface |
| Web Dashboard V5 | Included | Local-only administration design |
| Multi-user identity and roles | Not implemented | Future work |
| External stable REST API | Not implemented | Future interface |
| Job cancellation/deletion | Not implemented | Future work |
| Push job updates | Not implemented | Current UI polls |
| Dynamic extension marketplace | Not implemented | Future work |
| Full Skills/Scripts/Libraries management UI | Not established in V5.1 | Proposed extension area |
| Factory sandboxing | Not implemented | Important security work |

## Unintegrated V6 REST draft

`factories/harness_v6_rest_api.zip` holds a draft REST API and a `web_factory` manifest. It is not part of V5.1 and is not loaded by the Harness. Before integrating it:

- `/v1/autofix` calls `HarnessService.autofix`, which does not exist in this repository.
- `web_factory` has a manifest but no `server.py`.
- With no API keys configured, `run_v6_rest.py` enables a fixed admin key (`dev-local-key`). Remove that fallback.
- It has no tests.

## Recommended development sequence

### Phase 1: Stabilize V5.1

- Add a reproducible Windows test matrix.
- Add Linux and Windows CI.
- Verify clean install from a fresh checkout.
- Pin and audit dependencies.
- Document all manifest fields and JSON-RPC methods.
- Add end-to-end tests for every factory.
- Standardize output directory behavior across factories.

### Phase 2: Extension lifecycle

Introduce a versioned extension contract for:

- Factories.
- Components.
- Skills.
- Scripts.
- Libraries.
- MCP server definitions.

Each package should declare ID, version, compatibility, dependencies, permissions, entry points, checksums, and lifecycle hooks. Do not merge these concepts into one ambiguous package type without a clear schema.

### Phase 3: Dashboard administration

Add controlled management operations:

- Install, enable, disable, update, rollback, and remove extensions.
- View versions, dependencies, health, logs, and permissions.
- Preview changes before applying them.
- Track installation and update history.
- Require confirmation for destructive or privileged actions.

### Phase 4: Stable external API

Design a separately versioned REST API that reuses the shared service layer. Include authentication, authorization, rate limiting, audit logging, request validation, and documented compatibility guarantees.

Do not treat the Dashboard's current internal routes as a public API.

### Phase 5: Secure execution

Evaluate isolated execution for third-party factories, including process restrictions, filesystem boundaries, network permissions, timeouts, resource limits, and package provenance.

### Phase 6: Ecosystem and interoperability

Potential integrations include MCP servers, external agent hosts, reusable templates, and package registries. Each integration should be an adapter or extension where possible, not a reason to hard-code provider-specific logic into Core.

## Architecture acceptance criteria

A future feature should not be considered complete until:

1. Its contract/schema is documented.
2. It has automated tests.
3. It has install, update, and failure behavior.
4. Its security boundary is described.
5. It is visible and manageable through the appropriate interface.
6. It does not introduce unnecessary Core coupling.
7. It has a migration path if it changes an existing contract.
