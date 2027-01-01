
import json
import sys
from pathlib import Path


FACTORY_NAME = "Demo Factory"


def describe():
    return {
        "id": "demo_factory",
        "name": FACTORY_NAME,
        "version": "1.0.0",
        "description": "A simple JSON-RPC demonstration factory"
    }


def health():
    return {
        "status": "healthy",
        "factory": "demo_factory"
    }


def validate(params):
    data = params.get("input", {})

    if not isinstance(data, dict):
        return {
            "valid": False,
            "errors": ["Input must be a JSON object"]
        }

    if not data.get("project_name"):
        return {
            "valid": False,
            "errors": ["project_name is required"]
        }

    return {
        "valid": True,
        "message": "Input is valid"
    }


def generate(params):
    data = params.get("input", {})
    project_name = data.get("project_name", "My Project")
    description = data.get("description", "")

    output_dir = Path.cwd() / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    project_data = {
        "project_name": project_name,
        "description": description,
        "factory": "demo_factory"
    }

    project_file = output_dir / "project.json"
    readme_file = output_dir / "README.md"

    project_file.write_text(
        json.dumps(project_data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    readme_file.write_text(
        f"# {project_name}\n\n{description}\n",
        encoding="utf-8"
    )

    return {
        "status": "success",
        "output_directory": str(output_dir),
        "files": ["project.json", "README.md"]
    }


def handle_request(request):
    if request.get("jsonrpc") != "2.0":
        raise ValueError("Only JSON-RPC 2.0 is supported")

    method = request.get("method")
    params = request.get("params", {})

    methods = {
        "factory.describe": lambda: describe(),
        "factory.health": lambda: health(),
        "factory.validate": lambda: validate(params),
        "factory.generate": lambda: generate(params),
        "factory.status": lambda: health()
    }

    if method not in methods:
        raise ValueError(f"Method not found: {method}")

    return methods[method]()


def main():
    for line in sys.stdin:
        request_id = None

        try:
            request = json.loads(line)
            request_id = request.get("id")

            result = handle_request(request)

            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result
            }

        except Exception as error:
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32000,
                    "message": str(error)
                }
            }

        print(json.dumps(response, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
