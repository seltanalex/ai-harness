# V3 Agents Factory - Verification Report

## Implemented
- Added `factories/agents_factory` without modifying `core/`.
- Manifest compatible with the V1 registry and JSON-RPC STDIO gateway.
- JSON specification validation and two templates: `basic_assistant`, `tool_agent`.
- Generates standalone Python projects with CLI entrypoint, OpenAI-compatible Chat Completions provider, environment-based API key, configuration, README, and offline tests.
- `tool_agent` supports explicit `/calc EXPRESSION` using a restricted AST evaluator; no eval/exec or shell execution.
- Generated project does not import the Harness.

## Explicit MVP limitations
- No autonomous LLM tool-call planning/dispatch.
- No memory, RAG, multi-agent orchestration, persistent conversations, dashboard, or approval workflow.
- Provider calls require a configured compatible endpoint and API key; live provider calls were not part of offline verification.
- API keys are supplied through environment variables; `.env.example` is a template, not a secrets loader.

## Verification performed
- Agents Factory unit/RPC/generation tests: 5 passed.
- API Factory V2 tests: 4 passed.
- V1 Core tests: 3 passed.
- Core discovered `agents_factory`, `api_factory`, and `demo_factory`.
- Through the real Core gateway: `factory.health`, `factory.templates.list`, `factory.validate`, and `factory.generate` succeeded.
- Generated agent executed through an injected offline fake provider.
- Restricted calculator accepted arithmetic and rejected a Python import/system-call expression.
- Core source files were not edited; SHA256 checks were recorded before and after implementation and compared.
