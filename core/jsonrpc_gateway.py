from __future__ import annotations
import json
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from typing import Any
from .errors import RpcError
from .registry import RegisteredItem

class JsonRpcGateway:
    """JSON-RPC 2.0 client for factory processes using newline-delimited STDIO."""

    def __init__(self, timeout_seconds: int = 30):
        self.timeout_seconds = timeout_seconds

    def call(self, factory: RegisteredItem, method: str,
             params: dict[str, Any] | None = None) -> dict[str, Any]:
        entry = factory.manifest["entrypoint"]
        command = entry.get("command")
        args = entry.get("args", [])
        if not command or not isinstance(args, list):
            raise RpcError("Factory entrypoint must contain command and args.")
        if command in ("python", "python3"):
            # Run factories with the same interpreter/venv as the Core.
            command = sys.executable
        request_id = str(uuid.uuid4())
        request = {"jsonrpc": "2.0", "id": request_id,
                   "method": method, "params": params or {}}
        try:
            process = subprocess.Popen(
                [command, *args],
                cwd=str(factory.directory),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8"
            )
        except OSError as exc:
            raise RpcError(f"Could not start factory process: {exc}") from exc

        try:
            stdout, stderr = process.communicate(
                json.dumps(request, ensure_ascii=False) + "\n",
                timeout=self.timeout_seconds
            )
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise RpcError(f"Factory timed out after {self.timeout_seconds} seconds.")

        if process.returncode != 0:
            detail = stderr.strip() or f"Process exited with code {process.returncode}"
            raise RpcError(f"Factory process failed: {detail}")
        lines = [line for line in stdout.splitlines() if line.strip()]
        if not lines:
            raise RpcError("Factory returned no JSON-RPC response.")
        try:
            response = json.loads(lines[-1])
        except json.JSONDecodeError as exc:
            raise RpcError("Factory returned invalid JSON on stdout.") from exc
        if response.get("jsonrpc") != "2.0" or response.get("id") != request_id:
            raise RpcError("Invalid JSON-RPC response or mismatched request id.")
        if "error" in response:
            raise RpcError(f"Factory RPC error: {response['error']}")
        if "result" not in response:
            raise RpcError("JSON-RPC response contains neither result nor error.")
        return response["result"]
