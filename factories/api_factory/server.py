from __future__ import annotations
import json, sys, traceback
from pathlib import Path
from engine.generator import Generator

ROOT = Path(__file__).resolve().parent
GENERATOR = Generator()

class RPCError(Exception):
    def __init__(self, code, message, data=None):
        self.code, self.message, self.data = code, message, data

def dispatch(method, params):
    params = params or {}
    if method == "factory.describe":
        return json.loads((ROOT / "factory.json").read_text(encoding="utf-8"))
    if method == "factory.health":
        return {"status": "ok", "factory": "api_factory", "version": "2.0.0"}
    if method == "factory.templates.list":
        return {"templates": GENERATOR.list_templates()}
    if method == "factory.validate":
        spec = params.get("specification")
        if spec is None: raise RPCError(-32602, "Missing parameter: specification")
        try: return GENERATOR.validate(spec)
        except Exception as exc: raise RPCError(-32010, str(exc))
    if method == "factory.generate":
        spec, output_dir = params.get("specification"), params.get("output_dir")
        if spec is None or not output_dir: raise RPCError(-32602, "Required parameters: specification, output_dir")
        try:
            target = Path(output_dir).expanduser().resolve()
            return GENERATOR.generate(spec, target)
        except Exception as exc: raise RPCError(-32011, str(exc))
    if method == "factory.status":
        return {"status": "idle", "active_jobs": 0}
    raise RPCError(-32601, f"Method not found: {method}")

def handle(request):
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or "method" not in request:
        return {"jsonrpc": "2.0", "id": request.get("id") if isinstance(request, dict) else None,
                "error": {"code": -32600, "message": "Invalid Request"}}
    request_id = request.get("id")
    try:
        result = dispatch(request["method"], request.get("params", {}))
        if "id" not in request: return None
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    except RPCError as exc:
        error = {"code": exc.code, "message": exc.message}
        if exc.data is not None: error["data"] = exc.data
        return {"jsonrpc": "2.0", "id": request_id, "error": error}
    except Exception as exc:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32603, "message": "Internal error", "data": str(exc)}}

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try:
            response = handle(json.loads(line))
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stderr.write(f"Request processing failed: {exc}\\n")
            sys.stderr.flush()

if __name__ == "__main__":
    main()
