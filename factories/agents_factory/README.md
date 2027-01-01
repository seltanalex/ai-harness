# Agents Factory V3

A plugin factory for Universal JSON AI Harness. It creates standalone Python AI-agent projects; generated projects do not import or require the Harness.

## MVP templates
- `basic_assistant`: conversational agent using an OpenAI-compatible Chat Completions endpoint.
- `tool_agent`: same chat runtime plus an explicitly invoked `/calc EXPRESSION` command for safe arithmetic. This is not autonomous LLM tool-calling.

## JSON-RPC methods
`factory.describe`, `factory.health`, `factory.templates.list`, `factory.validate`, `factory.generate`, `factory.status`.

## Generate through the core
Use factory id `agents_factory`, method `factory.generate`, and pass `specification` plus an absolute `output_dir`. The sample specifications are in this directory.

## Security boundaries
- API keys are read from an environment variable and never written to generated `agent.json`.
- No secrets are embedded in generated source.
- No `eval`, `exec`, shell execution, or arbitrary tool dispatch is provided.
- Generated projects call an explicitly configured OpenAI-compatible endpoint.
- The factory itself is executable code; install only trusted factories.

## Current scope
The `tool_agent` template supports `/calc EXPRESSION` as an explicit local command. Automatic LLM tool-call planning/dispatch, memory, RAG, multi-agent orchestration, and approval workflows are not implemented in this MVP.
