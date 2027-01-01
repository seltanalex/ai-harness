"""Validation for cli_factory specifications.

Returns ``(valid: bool, errors: list[str])`` where each error is in the
``path: message`` form the Core diagnostics engine can parse.
"""
from __future__ import annotations

from .spec import (
    ACTIONS,
    COMMAND_NAME_RE,
    FIELD_NAME_RE,
    FIELD_TYPES,
    PROJECT_ID_RE,
    PROJECT_VERSION_RE,
    RECORD_NAME_RE,
    RESERVED_FIELDS,
)


def validate_spec(spec) -> tuple[bool, list[str]]:
    errors: list[str] = []

    if not isinstance(spec, dict):
        return False, ["spec: Specification must be a JSON object."]

    # ---- project -------------------------------------------------------
    project = spec.get("project")
    if not isinstance(project, dict):
        errors.append("project: 'project' is required and must be an object.")
    else:
        pid = project.get("id")
        if not isinstance(pid, str) or not PROJECT_ID_RE.match(pid or ""):
            errors.append(
                "project.id: Must match ^[a-z][a-z0-9_]{2,48}$ "
                "(lowercase letters, digits and underscores)."
            )
        pname = project.get("name")
        if not isinstance(pname, str) or not pname.strip():
            errors.append("project.name: Must be a non-empty string.")
        pver = project.get("version")
        if pver is not None and (not isinstance(pver, str) or not PROJECT_VERSION_RE.match(pver)):
            errors.append("project.version: Must be a semantic version like '0.1.0'.")
        pdesc = project.get("description")
        if pdesc is not None and not isinstance(pdesc, str):
            errors.append("project.description: Must be a string.")

    # ---- record --------------------------------------------------------
    record = spec.get("record")
    field_names: list[str] = []
    if not isinstance(record, dict):
        errors.append("record: 'record' is required and must be an object.")
    else:
        rname = record.get("name")
        if not isinstance(rname, str) or not RECORD_NAME_RE.match(rname or ""):
            errors.append("record.name: Must match ^[a-z][a-z0-9_]{1,40}$.")
        rplural = record.get("plural")
        if rplural is not None and (not isinstance(rplural, str) or not rplural.strip()):
            errors.append("record.plural: Must be a non-empty string.")
        fields = record.get("fields")
        if not isinstance(fields, list) or len(fields) == 0:
            errors.append("record.fields: Must be a non-empty array of field definitions.")
        else:
            seen: dict[str, int] = {}
            for i, f in enumerate(fields):
                if not isinstance(f, dict):
                    errors.append(f"record.fields/{i}: Each field must be an object.")
                    continue
                fname = f.get("name")
                if not isinstance(fname, str) or not FIELD_NAME_RE.match(fname or ""):
                    errors.append(
                        f"record.fields/{i}.name: Must be a valid identifier "
                        "(letters, digits and underscores)."
                    )
                else:
                    if fname in RESERVED_FIELDS:
                        errors.append(f"record.fields/{i}.name: '{fname}' is reserved; choose another name.")
                    if fname in seen:
                        errors.append(f"record.fields/{i}.name: Duplicate field '{fname}'.")
                    seen[fname] = i
                    field_names.append(fname)
                ftype = f.get("type")
                if ftype not in FIELD_TYPES:
                    errors.append(f"record.fields/{i}.type: Must be one of {sorted(FIELD_TYPES)}.")
                if ftype == "choice":
                    choices = f.get("choices")
                    if not isinstance(choices, list) or len(choices) == 0:
                        errors.append(
                            f"record.fields/{i}.choices: 'choice' fields require a "
                            "non-empty 'choices' array."
                        )
                freq = f.get("required")
                if freq is not None and not isinstance(freq, bool):
                    errors.append(f"record.fields/{i}.required: Must be a boolean.")

    # ---- storage -------------------------------------------------------
    storage = spec.get("storage")
    if storage is not None:
        if not isinstance(storage, dict):
            errors.append("storage: Must be an object.")
        else:
            st = storage.get("type")
            if st is not None and st != "json":
                errors.append("storage.type: Only 'json' storage is supported.")
            sp = storage.get("path")
            if sp is not None and not isinstance(sp, str):
                errors.append("storage.path: Must be a string.")

    # ---- cli -----------------------------------------------------------
    cli = spec.get("cli")
    if cli is not None:
        if not isinstance(cli, dict):
            errors.append("cli: Must be an object.")
        else:
            for k in ("version_flag", "color"):
                if k in cli and not isinstance(cli[k], bool):
                    errors.append(f"cli.{k}: Must be a boolean.")
            if "entrypoint" in cli and not isinstance(cli["entrypoint"], str):
                errors.append("cli.entrypoint: Must be a string.")

    # ---- commands ------------------------------------------------------
    commands = spec.get("commands")
    if not isinstance(commands, list) or len(commands) == 0:
        errors.append("commands: Must be a non-empty array of command definitions.")
    else:
        cseen: dict[str, int] = {}
        has_add = False
        for i, c in enumerate(commands):
            if not isinstance(c, dict):
                errors.append(f"commands/{i}: Each command must be an object.")
                continue
            cname = c.get("name")
            if not isinstance(cname, str) or not COMMAND_NAME_RE.match(cname or ""):
                errors.append(
                    f"commands/{i}.name: Must match ^[a-z][a-z0-9-]{{1,40}}$ "
                    "(lowercase letters, digits and hyphens)."
                )
            else:
                if cname in cseen:
                    errors.append(f"commands/{i}.name: Duplicate command '{cname}'.")
                cseen[cname] = i
            action = c.get("action")
            if action not in ACTIONS:
                errors.append(f"commands/{i}.action: Must be one of {sorted(ACTIONS)}.")
            else:
                if action == "add":
                    has_add = True
                if action in ("mark",):
                    tf = c.get("target_field")
                    if not isinstance(tf, str) or tf not in field_names:
                        errors.append(
                            f"commands/{i}.target_field: Must reference an existing record field."
                        )
                collect = c.get("collect")
                if collect is not None:
                    if not isinstance(collect, list):
                        errors.append(f"commands/{i}.collect: Must be an array of field names.")
                    else:
                        for cf in collect:
                            if cf not in field_names:
                                errors.append(
                                    f"commands/{i}.collect: Field '{cf}' is not defined in record.fields."
                                )
            chelp = c.get("help")
            if chelp is not None and not isinstance(chelp, str):
                errors.append(f"commands/{i}.help: Must be a string.")
        if not has_add:
            errors.append("commands: At least one command must have action 'add'.")

    return (len(errors) == 0, errors)
