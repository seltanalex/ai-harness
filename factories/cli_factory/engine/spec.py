"""Specification constants and validation patterns for cli_factory."""
from __future__ import annotations

import re

PROJECT_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,48}$")
PROJECT_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
RECORD_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
FIELD_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
COMMAND_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,40}$")

FIELD_TYPES = {"string", "int", "float", "bool", "choice", "path"}
ACTIONS = {"add", "list", "get", "update", "set", "delete", "mark"}

DEFAULT_SPEC_VERSION = "1.0"

# Field names the generated runtime reserves for its own bookkeeping.
RESERVED_FIELDS = {"id", "created_at"}
