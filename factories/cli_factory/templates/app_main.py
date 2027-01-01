"""Generated CLI application (argparse, standard library only).

Everything behavioural -- commands, fields, choices, defaults -- comes from
``app.config.CLI_CONFIG``, which the factory embeds at generation time.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import store
from .config import CLI_CONFIG


def _flag(field: dict) -> str:
    return "--" + field["name"].replace("_", "-")


def _field_help(field: dict) -> str:
    return field.get("help") or field.get("label") or f"Value for {field['name']}"


def _add_field_argument(parser: argparse.ArgumentParser, field: dict, *, for_update: bool) -> None:
    ftype = field.get("type", "string")
    kwargs: dict = {"dest": field["name"], "help": _field_help(field)}
    if ftype == "bool":
        kwargs["action"] = argparse.BooleanOptionalAction
        kwargs["default"] = None if for_update else field.get("default", False)
    elif ftype == "int":
        kwargs["type"] = int
        kwargs["default"] = None if for_update else field.get("default")
    elif ftype == "float":
        kwargs["type"] = float
        kwargs["default"] = None if for_update else field.get("default")
    elif ftype == "choice":
        kwargs["choices"] = field.get("choices") or []
        kwargs["default"] = None if for_update else field.get("default")
    else:  # string, path
        kwargs["default"] = None if for_update else field.get("default")
    if (
        not for_update
        and field.get("required")
        and ftype != "bool"
        and "default" not in field
    ):
        kwargs["required"] = True
    parser.add_argument(_flag(field), **kwargs)


def _format_record(record: dict, fields: list[dict]) -> str:
    parts = [f"#{record.get('id')}"]
    for field in fields:
        name = field["name"]
        if name in record and record[name] is not None:
            parts.append(f"{name}={record[name]}")
    return "  ".join(parts)


def _emit(args: argparse.Namespace, text: str, data) -> None:
    if getattr(args, "json", False):
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(text)


def _not_found(record_id: int) -> int:
    print(f"Error: record #{record_id} not found.", file=sys.stderr)
    return 1


def build_parser() -> argparse.ArgumentParser:
    project = CLI_CONFIG.get("project") or {}
    cli_cfg = CLI_CONFIG.get("cli") or {}
    fields: list[dict] = (CLI_CONFIG.get("record") or {}).get("fields") or []
    field_by_name = {f["name"]: f for f in fields}
    commands: list[dict] = CLI_CONFIG.get("commands") or []

    description = (
        cli_cfg.get("help")
        or project.get("description")
        or project.get("name")
        or "Command line application"
    )
    parser = argparse.ArgumentParser(prog=project.get("id"), description=description)
    if cli_cfg.get("version_flag", True):
        version = project.get("version") or "0.1.0"
        parser.add_argument(
            "--version", action="version",
            version=f"{project.get('name') or project.get('id')} {version}",
        )
    parser.add_argument(
        "--json", action="store_true",
        help="Print machine-readable JSON instead of plain text.",
    )
    sub = parser.add_subparsers(dest="command", metavar="command")
    if commands:
        sub.required = True

    for cmd in commands:
        name = cmd.get("name")
        action = cmd.get("action")
        sub_p = sub.add_parser(name, help=cmd.get("help") or f"{action} records")
        collect_names = cmd.get("collect") or [f["name"] for f in fields]

        if action == "add":
            for fname in collect_names:
                if fname in field_by_name:
                    _add_field_argument(sub_p, field_by_name[fname], for_update=False)
        elif action in ("update", "set"):
            sub_p.add_argument("id", type=int, help="Record id to update")
            for fname in collect_names:
                if fname in field_by_name:
                    _add_field_argument(sub_p, field_by_name[fname], for_update=True)
        elif action == "list":
            for field in fields:
                if field.get("type") in ("choice", "bool"):
                    _add_field_argument(sub_p, field, for_update=True)
        elif action in ("get", "show"):
            sub_p.add_argument("id", type=int, help="Record id to show")
        elif action == "delete":
            sub_p.add_argument("id", type=int, help="Record id to delete")
        elif action == "mark":
            sub_p.add_argument("id", type=int, help="Record id to mark")
            sub_p.add_argument(
                "--value", dest="mark_value", default=None,
                help="Value to set (defaults to the command's configured value)",
            )
        sub_p.set_defaults(_cmd=cmd)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = getattr(args, "_cmd", None)
    if cmd is None:
        parser.print_help()
        return 2

    action = cmd.get("action")
    fields: list[dict] = (CLI_CONFIG.get("record") or {}).get("fields") or []
    path = store.resolve_path(CLI_CONFIG)
    collect_names = cmd.get("collect") or [f["name"] for f in fields]

    try:
        if action == "add":
            values = {
                n: getattr(args, n)
                for n in collect_names
                if getattr(args, n, None) is not None
            }
            record = store.add_record(path, fields, values)
            _emit(args, f"Created #{record['id']}: {_format_record(record, fields)}", record)
            return 0

        if action == "list":
            filters = {
                f["name"]: getattr(args, f["name"])
                for f in fields
                if getattr(args, f["name"], None) is not None
            }
            records = store.list_records(path, filters)
            if getattr(args, "json", False):
                _emit(args, "", records)
            elif not records:
                print("No records found.")
            else:
                for record in records:
                    print(_format_record(record, fields))
            return 0

        if action in ("get", "show"):
            record = store.get_record(path, args.id)
            if record is None:
                return _not_found(args.id)
            _emit(args, _format_record(record, fields), record)
            return 0

        if action in ("update", "set"):
            updates = {
                n: getattr(args, n)
                for n in collect_names
                if getattr(args, n, None) is not None
            }
            if not updates:
                print("Error: nothing to update; pass at least one field flag.", file=sys.stderr)
                return 2
            record = store.update_record(path, args.id, updates)
            if record is None:
                return _not_found(args.id)
            _emit(args, f"Updated #{record['id']}: {_format_record(record, fields)}", record)
            return 0

        if action == "delete":
            if not store.delete_record(path, args.id):
                return _not_found(args.id)
            _emit(args, f"Deleted #{args.id}.", {"deleted": args.id})
            return 0

        if action == "mark":
            target = cmd.get("target_field")
            value = cmd.get("value", getattr(args, "mark_value", None))
            if value is None:
                target_field = next((f for f in fields if f["name"] == target), {})
                if target_field.get("type") == "bool":
                    value = True
                else:
                    print(
                        "Error: mark command needs a value "
                        "(configure 'value' in the spec or pass --value).",
                        file=sys.stderr,
                    )
                    return 2
            record = store.update_record(path, args.id, {target: value})
            if record is None:
                return _not_found(args.id)
            _emit(args, f"Updated #{record['id']}: {_format_record(record, fields)}", record)
            return 0

        print(f"Error: unsupported action '{action}'.", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
