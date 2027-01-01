"""V4 interactive menu: colored, numbered, with sub-menus. Built on HarnessService."""
from __future__ import annotations

from typing import Any

from core.errors import HarnessError
from .ui import UI, Back, STATUS_STYLE


# ---------------------------------------------------------------- screens
def show_status(app, ui: UI) -> None:
    s = app.service.status()
    ui.say(f"Core: {s['core']['name']} v{s['core']['version']}", "bold cyan")
    ui.say(f"Factories : {len(s['factories'])}", "green")
    ui.say(f"Components: {len(s['components'])}", "green")
    jobs = ", ".join(f"{k}={v}" for k, v in sorted(s["jobs_by_status"].items())) or "none"
    ui.say(f"Jobs      : {s['jobs_count']} ({jobs})", "green")
    for error in s["discovery_errors"]:
        ui.warn(f"Manifest error: {error}")


def list_factories(app, ui: UI) -> list[dict[str, Any]]:
    factories = app.service.list_factories()
    if not factories:
        ui.warn("No factories installed.")
    else:
        ui.table(["ID", "Name", "Version", "Methods"],
                 [[f["id"], f["name"], f["version"], len(f["capabilities"])] for f in factories],
                 ["bold", None, "green", "dim"])
    return factories


def list_components(app, ui: UI) -> None:
    items = app.registry.list("component")
    if not items:
        ui.warn("No components are registered yet.")
        return
    ui.table(["ID", "Name", "Version"], [[i.id, i.manifest["name"], i.manifest["version"]] for i in items])


def list_jobs(app, ui: UI) -> list[dict[str, Any]]:
    jobs = app.service.list_jobs()
    if not jobs:
        ui.warn("No jobs recorded.")
        return jobs
    ui.table(["#", "Job", "Factory", "Status", "Created"],
             [[i, j["job_id"][:8], j["factory_id"], j["status"], j.get("created_at", "")[:19]]
              for i, j in enumerate(jobs, 1)])
    return jobs


def show_job(ui: UI, job: dict[str, Any]) -> None:
    style = STATUS_STYLE.get(job["status"], "white")
    ui.say(f"Job {job['job_id']}", "bold")
    ui.say(f"  factory     : {job['factory_id']}")
    ui.say(f"  status      : {job['status']}", style)
    for key in ("created_at", "started_at", "finished_at", "output_dir"):
        if job.get(key):
            ui.say(f"  {key:<11}: {job[key]}")
    if job.get("error"):
        ui.err(job["error"])
    if job.get("result"):
        ui.say("  result:", "bold")
        ui.json(job["result"])


def choose_factory(app, ui: UI, heading: str = "Choose a factory") -> str | None:
    factories = app.service.list_factories()
    idx = ui.pick(heading, [f"{f['id']}  ({f['name']} v{f['version']})" for f in factories])
    return None if idx is None else factories[idx]["id"]


# --------------------------------------------------------------- workflows
def validate_json_file(app, ui: UI) -> None:
    path = ui.ask("JSON file path")
    if not path:
        return
    try:
        data = app.service.parse_json(path)
    except HarnessError as exc:
        ui.err(str(exc))
        return
    ui.ok("Valid JSON object.")
    ui.json(data)


def generate_wizard(app, ui: UI) -> None:
    factory_id = choose_factory(app, ui, "Generate with which factory?")
    if not factory_id:
        return
    examples = app.service.examples(factory_id)
    options = [f"Example: {e['name']}" for e in examples] + ["Load a JSON file from disk"]
    idx = ui.pick("Specification source", options)
    if idx is None:
        return
    try:
        if idx < len(examples):
            spec = examples[idx]["content"]
            ui.ok(f"Using example {examples[idx]['name']}")
        else:
            spec = app.service.parse_json(ui.ask("JSON file path"))
        check = app.service.validate(factory_id, spec)
        if not check.get("valid", False):
            ui.err("Validation failed:")
            for e in check.get("errors", []):
                ui.say(f"  - {e}", "red")
            return
        ui.ok("Specification is valid.")
        if not ui.confirm("Generate now?"):
            return
        job = app.service.generate(factory_id, spec, wait=True)
    except HarnessError as exc:
        ui.err(str(exc))
        return
    show_job(ui, job)


def factories_menu(app, ui: UI) -> None:
    while True:
        choice = ui.menu("FACTORIES", [("list", "List factories"), ("details", "Factory details & dependencies"),
                                       ("health", "Health check"), ("templates", "List templates")])
        if choice is None:
            return
        if choice == "list":
            list_factories(app, ui)
        else:
            factory_id = choose_factory(app, ui)
            if not factory_id:
                continue
            try:
                if choice == "details":
                    d = app.service.factory_details(factory_id)
                    dep = d["dependencies"]
                    ui.say(f"{factory_id}: {d['manifest']['name']} v{d['manifest']['version']}", "bold")
                    ui.say(f"Capabilities: {', '.join(d['manifest']['capabilities'])}")
                    ui.say(f"Examples    : {', '.join(d['examples']) or 'none'}")
                    ui.say(f"Dependencies: {dep['status']}", "green" if dep["status"] == "ok" else "yellow")
                    for pkg in dep["packages"]:
                        ui.say(f"  {'✔' if pkg['installed'] else '✖'} {pkg['name']} {pkg.get('version', '')}",
                               "green" if pkg["installed"] else "red")
                    if dep["missing"]:
                        ui.warn("Install missing packages: pip install -r " + str(
                            app.registry.get("factory", factory_id).directory / "requirements.txt"))
                elif choice == "health":
                    h = app.service.factory_health(factory_id)
                    (ui.ok if h["ok"] else ui.err)(f"{factory_id}: {'healthy' if h['ok'] else h['error']} ({h['latency_ms']} ms)")
                else:
                    ui.json(app.service.templates(factory_id))
            except HarnessError as exc:
                ui.err(str(exc))
        ui.pause()


def jobs_menu(app, ui: UI) -> None:
    while True:
        jobs = list_jobs(app, ui)
        if not jobs:
            ui.pause()
            return
        raw = ui.ask("Job number for details (0 = back)", "0")
        if raw in ("0", "b", ""):
            return
        if raw.isdigit() and 1 <= int(raw) <= len(jobs):
            show_job(ui, jobs[int(raw) - 1])
            ui.pause()
        else:
            ui.warn("Invalid job number.")


def serve_dashboard(app, ui: UI) -> None:
    from interfaces.web.server import serve
    cfg = app.config.data["web"]
    ui.say(f"Starting dashboard on http://{cfg['host']}:{cfg['port']}  (Ctrl+C to stop)", "bold cyan")
    serve(app, cfg["host"], int(cfg["port"]), open_browser=ui.confirm("Open in browser?", True))


# --------------------------------------------------------------------- main
def run_menu(app, ui: UI | None = None) -> int:
    ui = ui or UI()
    options = [
        ("status", "System status"),
        ("factories", "Factories"),
        ("generate", "Generate project from JSON"),
        ("jobs", "Jobs"),
        ("components", "Components"),
        ("validate", "Validate JSON file"),
        ("discover", "Rediscover factories and components"),
        ("web", "Start Web Dashboard (V5)"),
    ]
    while True:
        ui.clear()
        ui.title("UNIVERSAL JSON AI HARNESS", f"v{app.config.data['core']['version']}")
        try:
            show_status(app, ui)
            choice = ui.menu("MAIN MENU", options, back_label="Exit")
            if choice is None:
                ui.say("Goodbye.", "cyan")
                return 0
            if choice == "status":
                show_status(app, ui)
            elif choice == "factories":
                factories_menu(app, ui)
                continue
            elif choice == "generate":
                generate_wizard(app, ui)
            elif choice == "jobs":
                jobs_menu(app, ui)
                continue
            elif choice == "components":
                list_components(app, ui)
            elif choice == "validate":
                validate_json_file(app, ui)
            elif choice == "discover":
                r = app.service.rediscover()
                ui.ok(f"Discovery completed: {r['factories']} factories, {r['components']} components.")
                for e in r["errors"]:
                    ui.warn(e)
            elif choice == "web":
                serve_dashboard(app, ui)
            ui.pause()
        except Back:
            ui.say("\nGoodbye.", "cyan")
            return 0
        except KeyboardInterrupt:
            ui.say("\nInterrupted.", "yellow")
            return 130
