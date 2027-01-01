# V1 + API Factory V2 Integration

- API Factory V2 manifest updated to the exact V1 required manifest shape.
- V1 Core source files were not modified.
- Factory discovery through `HarnessApplication`: PASS.
- JSON-RPC `factory.health`: PASS.
- JSON-RPC `factory.templates.list`: PASS.
- JSON-RPC `factory.validate`: PASS.
- JSON-RPC `factory.generate`: PASS.
- Generated FastAPI health endpoint: PASS.
- Generated CRUD create/read/update/delete: PASS.
- API Factory tests: 4 passed.

Note: install `factories/api_factory/requirements.txt` into the same Python environment
used by the Harness. The V1 gateway starts the manifest entrypoint command (`python`)
as a child process.
