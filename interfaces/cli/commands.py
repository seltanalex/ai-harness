"""CLI entry: no arguments opens the interactive menu; subcommands are scriptable (use --json)."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from core.errors import HarnessError
from . import menu
from .ui import UI, Back


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="main.py", description="Universal JSON AI Harness")
    p.add_argument("--json", action="store_true", help="machine-readable JSON output")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("menu", help="interactive menu (default)")
    sub.add_parser("status", help="system status")
    sub.add_parser("factories", help="list factories")
    sub.add_parser("components", help="list components")
    sub.add_parser("jobs", help="list jobs")
    f = sub.add_parser("factory", help="factory details and dependency check"); f.add_argument("factory_id")
    d = sub.add_parser("install-deps", help="pip-install a factory's declared packages"); d.add_argument("factory_id")
    h = sub.add_parser("health", help="factory health check"); h.add_argument("factory_id")
    j = sub.add_parser("job", help="show one job"); j.add_argument("job_id")
    v = sub.add_parser("validate", help="validate a JSON spec with a factory")
    v.add_argument("factory_id"); v.add_argument("file")
    g = sub.add_parser("generate", help="generate a project from a JSON spec")
    g.add_argument("factory_id"); g.add_argument("file")
    s = sub.add_parser("serve", help="start the web dashboard")
    s.add_argument("--host"); s.add_argument("--port", type=int); s.add_argument("--open", action="store_true")
    return p


def _emit(ui: UI, as_json: bool, data: Any, human) -> None:
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        human()


def main(app, argv: list[str] | None = None, ui: UI | None = None) -> int:
    args = build_parser().parse_args(argv)
    ui = ui or UI(clear=False if args.command else None)
    svc = app.service
    try:
        if args.command in (None, "menu"):
            return menu.run_menu(app, ui)
        if args.command == "status":
            data = svc.status()
            _emit(ui, args.json, data, lambda: menu.show_status(app, ui))
        elif args.command == "factories":
            _emit(ui, args.json, svc.list_factories(), lambda: menu.list_factories(app, ui))
        elif args.command == "components":
            _emit(ui, args.json, [i.manifest for i in app.registry.list("component")], lambda: menu.list_components(app, ui))
        elif args.command == "jobs":
            _emit(ui, args.json, svc.list_jobs(), lambda: menu.list_jobs(app, ui))
        elif args.command == "job":
            job = svc.get_job(args.job_id)
            _emit(ui, args.json, job, lambda: menu.show_job(ui, job))
        elif args.command == "factory":
            d = svc.factory_details(args.factory_id)
            _emit(ui, args.json, d, lambda: ui.json(d))
            return 0 if d["dependencies"]["status"] == "ok" else 2
        elif args.command == "install-deps":
            r = svc.install_dependencies(args.factory_id, quiet=args.json)
            _emit(ui, args.json, r, lambda: ui.ok(
                f"Installed: {', '.join(r['requirements'])}" if r["requirements"] else "No packages declared."))
            return 0 if r["dependencies"]["status"] == "ok" else 2
        elif args.command == "health":
            h = svc.factory_health(args.factory_id)
            _emit(ui, args.json, h, lambda: (ui.ok if h["ok"] else ui.err)(
                f"{args.factory_id}: {'healthy' if h['ok'] else h['error']} ({h['latency_ms']} ms)"))
            return 0 if h["ok"] else 1
        elif args.command == "validate":
            spec = svc.parse_json(args.file)
            r = svc.validate(args.factory_id, spec)
            def human():
                if r.get("valid"):
                    ui.ok("Valid.")
                else:
                    ui.err("Invalid:")
                    for e in r.get("errors", []):
                        ui.say(f"  - {e}", "red")
            _emit(ui, args.json, r, human)
            return 0 if r.get("valid") else 1
        elif args.command == "generate":
            job = svc.generate(args.factory_id, svc.parse_json(args.file), wait=True)
            _emit(ui, args.json, job, lambda: menu.show_job(ui, job))
            return 0 if job["status"] == "succeeded" else 1
        elif args.command == "serve":
            from interfaces.web.server import serve
            cfg = app.config.data["web"]
            serve(app, args.host or cfg["host"], args.port or int(cfg["port"]), open_browser=args.open)
        return 0
    except HarnessError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        else:
            ui.err(str(exc))
        return 1
    except (Back, KeyboardInterrupt):
        return 130
