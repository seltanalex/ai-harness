# Contributing to Universal AI Harness

Thank you for considering a contribution. This project is intended to grow through independently maintainable factories, components, interfaces, and tooling while keeping the Core stable.

Before starting, read the [README](README.md), [Architecture](docs/ARCHITECTURE.md), and [Security Policy](docs/SECURITY.md).

## 1. Ways to contribute

Useful contributions include:

- Bug fixes in the Core, CLI, Dashboard, or existing factories.
- New factories that follow the manifest and JSON-RPC contract.
- New templates and validated JSON examples.
- Components, skills, scripts, and reusable libraries with clear ownership and dependency declarations.
- Tests, installation improvements, documentation, and security hardening.
- Reproducible bug reports and design proposals.

For large changes, open an issue first to discuss scope and compatibility.

## 2. Development setup

Use Python 3.10 or newer.

### Windows

```powershell
.\install.cmd
.\.venv\Scripts\python.exe -m pip install pytest
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pytest
```

Install factory-specific dependencies only when working on that factory:

```bash
python -m pip install -r factories/api_factory/requirements.txt
python -m pip install -r factories/agents_factory/requirements.txt
```

Use one consistent Python interpreter for installation, tests, and execution.

## 3. Branch and commit conventions

- Create a focused branch from the current default branch.
- Keep each pull request limited to one coherent change.
- Use descriptive commit messages, for example:
  - `fix: handle malformed factory manifest`
  - `feat(api-factory): add pagination template`
  - `docs: clarify local dashboard security`
  - `test(core): cover factory timeout handling`
- Avoid unrelated formatting or generated files in functional changes.

## 4. Architecture rules

These rules protect the project's central design goal.

### Core

- Do not add factory-specific business logic to `core/`.
- Do not require Core edits merely to register a new factory when the existing manifest and gateway contracts are sufficient.
- Keep shared lifecycle, validation, job, and output policies in the shared service layer.
- Preserve existing JSON-RPC behavior unless a versioned migration is proposed.
- Keep configuration explicit and validate new settings.

### Factories

- A factory must have a unique, stable `factory_id`.
- Include a manifest compatible with `schemas/factory-manifest.schema.json`.
- Implement the documented JSON-RPC STDIO contract.
- Provide health and template/example discovery behavior where required by the current contract.
- Validate input specifications before generation.
- Keep generated output separate from the Harness source tree.
- Document dependencies, supported templates, outputs, limitations, and security implications.
- Do not assume that the factory process is sandboxed.

### Components, Skills, Scripts, and Libraries

- Keep each extension independently identifiable and versioned.
- Declare dependencies and compatibility requirements.
- Avoid hidden global state and undeclared side effects.
- Document installation, update, removal, and rollback behavior.
- Never bundle credentials, private keys, personal data, or production secrets.

## 5. Testing requirements

Run the relevant test suite before opening a pull request.

Core and interfaces:

```bash
python -m pytest tests -q
```

API Factory:

```bash
python -m pytest factories/api_factory/tests/test_factory.py -q
```

Agents Factory:

```bash
python -m pytest factories/agents_factory/tests_test.py -q
```

Run the suites in separate invocations because the two factory implementations use a local package named `engine`.

For a new factory, include tests for:

- Manifest validation and discovery.
- JSON-RPC request/response behavior.
- Health checks and template listing.
- Valid and invalid specifications.
- Generation output and expected files.
- Failure paths and missing dependencies.
- Security-sensitive input handling.

Do not claim an operating system is supported unless the relevant install, run, and test paths have been checked on that operating system.

## 6. JSON and schema changes

- Update the relevant JSON Schema when the specification contract changes.
- Include at least one valid example and, where useful, invalid examples.
- Keep validation errors actionable and specific.
- Do not silently rewrite user specifications.
- If an automatic repair is introduced, make the patch explicit, bounded, and reviewable.
- Preserve backward compatibility where practical; otherwise document the migration.

## 7. Pull request checklist

Before submitting:

- [ ] The change has a clear purpose and scope.
- [ ] Core/factory separation is preserved.
- [ ] Tests pass for the affected area.
- [ ] New dependencies are justified and documented.
- [ ] Schemas and examples are updated where necessary.
- [ ] No secrets, local paths, caches, generated outputs, or unrelated files are included.
- [ ] Security implications are documented.
- [ ] User-facing documentation is updated.
- [ ] The PR description explains the problem, solution, tests, and compatibility impact.

## 8. Reporting bugs

Include:

- Harness version or commit.
- Operating system and Python version.
- Exact command or UI workflow.
- Expected behavior and actual behavior.
- Relevant sanitized logs and diagnostics.
- A minimal JSON specification that reproduces the issue, if applicable.

Never attach API keys, access tokens, private customer data, or unredacted environment files.

## 9. Security vulnerabilities

Do not report exploitable vulnerabilities in a public issue. Follow the private reporting instructions in [SECURITY.md](docs/SECURITY.md).

## 10. License and contributions

By submitting a contribution, you agree that it may be distributed under the project's applicable license, subject to any separate written agreement. The project currently proposes Apache-2.0; the repository's final `LICENSE` and any future contributor agreement govern once finalized.

Unless a pull request explicitly states otherwise and the maintainers agree before review, contributions are submitted under the same project license. Do not submit code or assets that you do not have the right to contribute.

## 11. AI-assisted contributions

AI-assisted work is welcome when the contributor remains responsible for it.

- Review generated code and documentation before submission.
- Verify claims against the implementation and tests.
- Disclose substantial AI-generated changes in the pull request description when relevant.
- Do not submit generated code containing copied proprietary material, secrets, or unverifiable dependencies.
