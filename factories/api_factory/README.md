# API Factory V2 - Integrated with Universal JSON AI Harness V1

This factory is discovered by the V1 Registry and invoked by its JSON-RPC 2.0 STDIO gateway.
The V1 Core source files are unchanged.

## Install factory dependencies
Run from the V1 project root after installing V1:

Windows CMD:
```cmd
.venv\Scripts\python.exe -m pip install -r factories\api_factory\requirements.txt
```

PowerShell:
```powershell
.\.venv\Scripts\python.exe -m pip install -r factories\api_factory\requirements.txt
```

If using a globally installed Python instead of the V1 virtual environment, install the
requirements into the same Python environment used to run `main.py` and ensure `python`
resolves to that interpreter when the Core starts child factory processes.

## Verify discovery and health
```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; from core.application import HarnessApplication; a=HarnessApplication(Path.cwd()); print([x.id for x in a.registry.list('factory')]); print(a.call_factory('api_factory','factory.health',{}))"
```

## Generate a project through Core JSON-RPC
```powershell
.\.venv\Scripts\python.exe -c "import json; from pathlib import Path; from core.application import HarnessApplication; a=HarnessApplication(Path.cwd()); s=json.loads(Path('factories/api_factory/examples_inventory.json').read_text(encoding='utf-8')); print(a.call_factory('api_factory','factory.generate',{'specification':s,'output_dir':str(Path('output/inventory_api').resolve())}))"
```

## Supported JSON-RPC methods
- `factory.describe`
- `factory.health`
- `factory.validate` (`params.specification`)
- `factory.templates.list`
- `factory.generate` (`params.specification`, `params.output_dir`)
- `factory.status`

## Current template
- FastAPI + SQLAlchemy + SQLite CRUD.

The generated project is standalone: it contains its own requirements and install/run scripts,
and it does not import the Harness or API Factory at runtime.

## Adding future frameworks
Implement an adapter with `framework`, `validate`, `generate`, and `get_template_info`,
then register it with `Generator.register_adapter()`. No V1 Core modification is required.
Flask and Django REST adapters are extension points, not implemented templates in this release.
