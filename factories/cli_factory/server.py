"""cli_factory JSON-RPC 2.0 over STDIO entrypoint.

Reads one JSON-RPC request per line from stdin, writes exactly one JSON line
per response to stdout, and logs to stderr. Factories must never write to
stdout except the protocol line.
"""
from __future__ import annotations

import json
import sys

from engine.describe import describe, health, status, templates_list
from engine.generate import GenerateError, generate
from engine.validate import validate_spec


class RpcError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _load_spec(raw):
    if isinstance(raw, (dict, list)):
        return raw
    if isinstance(raw, str):
        return json.loads(raw)
    raise ValueError("specification must be an object or JSON text")


def dispatch(method, params):
    if method == "factory.describe":
        return describe()
    if method == "factory.health":
        return health()
    if method == "factory.status":
        return status()
    if method == "factory.templates.list":
        return templates_list()

    if method == "factory.validate":
        spec_raw = params.get("specification")
        if spec_raw is None:
            spec_raw = params.get("input")
        if spec_raw is None:
            raise RpcError(-32602, "Missing 'specification' in params.")
        try:
            spec = _load_spec(spec_raw)
        except Exception as exc:  # noqa: BLE001
            raise RpcError(-32602, f"Specification is not valid JSON: {exc}")
        valid, errors = validate_spec(spec)
        return {"valid": valid, "errors": errors}

    if method == "factory.generate":
        spec_raw = params.get("specification")
        if spec_raw is None:
            spec_raw = params.get("input")
        output_dir = params.get("output_dir")
        if spec_raw is None:
            raise RpcError(-32602, "Missing 'specification' in params.")
        if not output_dir:
            raise RpcError(-32602, "Missing 'output_dir' in params.")
        try:
            spec = _load_spec(spec_raw)
        except Exception as exc:  # noqa: BLE001
            raise RpcError(-32602, f"Specification is not valid JSON: {exc}")
        try:
            return generate(spec, output_dir)
        except GenerateError as exc:
            raise RpcError(exc.code, exc.message)
        except Exception as exc:  # noqa: BLE001
            raise RpcError(-32603, f"Generation failed: {exc}")

    raise RpcError(-32601, f"Method not found: {method}")


def _respond(rid, result, error):
    resp = {"jsonrpc": "2.0", "id": rid}
    if error is not None:
        resp["error"] = error
    else:
        resp["result"] = result
    sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:  # noqa: BLE001
            _respond(None, None, {"code": -32700, "message": "Parse error"})
            continue
        rid = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}
        try:
            result = dispatch(method, params)
            _respond(rid, result, None)
        except RpcError as exc:
            _respond(rid, None, {"code": exc.code, "message": exc.message})


if __name__ == "__main__":
    main()
