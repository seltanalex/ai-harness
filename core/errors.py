class HarnessError(Exception):
    """Base exception for expected Harness errors."""

class ManifestError(HarnessError):
    """Invalid or unsupported factory/component manifest."""

class RegistryError(HarnessError):
    """Registry operation failed."""

class RpcError(HarnessError):
    """JSON-RPC communication failed."""
