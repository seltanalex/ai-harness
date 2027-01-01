# Factories and Manifests

## 1. What is a factory?

A factory is an independently packaged generator or worker that accepts structured input and performs a defined task. In this project, factories are discovered from manifests and invoked through the Core's JSON-RPC 2.0 STDIO gateway.

A factory should own its templates, validation rules, generation logic, tests, and factory-specific dependencies.

## 2. Current examples

| Factory ID | Purpose | Current status |
|---|---|---|
| `demo_factory` | Core integration example | Included |
| `api_factory` | Generates standalone FastAPI projects | V2 included |
| `agents_factory` | Generates standalone Python agent projects | V3 included |

## 3. Manifest and schemas

The repository includes:

- `schemas/factory-manifest.schema.json`
- `schemas/component-manifest.schema.json`

Each factory has its own `factory.json`. The manifest is the discovery and process-integration declaration. Consult the schema and existing factory manifests for the exact required fields and types.

Do not copy a manifest and leave stale IDs, paths, commands, or dependency declarations.

## 4. JSON-RPC process contract

The current gateway communicates with factory processes using JSON-RPC 2.0 over STDIO.

General expectations:

- Standard output is reserved for protocol messages.
- Diagnostic logging should go to standard error.
- Requests and responses must follow JSON-RPC 2.0 framing/shape expected by the gateway.
- Invalid methods and invalid parameters should return structured errors.
- A factory should fail clearly when required dependencies or configuration are missing.

The precise methods and parameter schemas must be verified against the gateway and factory implementations in the current release. Existing factories are the compatibility examples.

## 5. Recommended factory layout

This is a recommended layout, not a strict requirement imposed on every current factory:

```text
factories/
└── example_factory/
    ├── factory.json
    ├── server.py
    ├── README.md
    ├── requirements.txt
    ├── schemas/
    ├── examples/
    ├── templates/
    ├── engine/
    ├── tests/
    └── scripts/
```

Keep the smallest practical dependency set. Avoid importing Core internals from generated projects.

## 6. Add a new factory

1. Choose a unique `factory_id`.
2. Create a new directory under `factories/`.
3. Add a manifest that conforms to the current factory manifest schema.
4. Implement the JSON-RPC STDIO server using the existing factories as examples.
5. Implement health and discovery behavior required by the current gateway contract.
6. Add specification validation and JSON examples.
7. Implement generation into the output directory supplied by the host.
8. Add tests for discovery, RPC, validation, generation, and failure handling.
9. Run Core tests and the new factory tests.
10. Verify the factory can be discovered without editing Core code.
11. Document dependencies, output files, limitations, and security implications.

## 7. Factory quality checklist

- [ ] Unique ID and valid manifest.
- [ ] No factory-specific branching added to Core.
- [ ] JSON-RPC messages are valid.
- [ ] Standard output is not polluted by logs.
- [ ] Health check returns useful information.
- [ ] Templates and examples are discoverable.
- [ ] Invalid JSON/specifications fail safely.
- [ ] Output paths are controlled and documented.
- [ ] Dependencies are declared and pinned where appropriate.
- [ ] Tests cover success and failure paths.
- [ ] README explains how to use the generated project.
- [ ] Generated project does not depend on the Harness unless explicitly intended.

## 8. Generated projects

A factory should state whether its generated project is standalone. The API and Agents factories in V5.1 are designed to generate projects that do not import or require the Harness at runtime.

Generated output should include, where relevant:

- A clear README.
- Dependency declarations.
- Configuration examples without real secrets.
- Installation and run scripts.
- Tests.
- License and third-party notices appropriate to the generated project.

Do not automatically apply the Harness license to generated output. The generated project's licensing policy must be explicit and legally reviewed where third-party templates or code are involved.
