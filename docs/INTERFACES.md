# CLI and Web Dashboard

## CLI V4

The CLI provides an interactive numbered menu and scriptable subcommands.

Start the menu:

```bash
python main.py
```

Use `python main.py --help` to inspect the commands supported by the checked-out version.

Common operations include status, factory discovery/details, health checks, components, validation, generation, jobs, dependency installation, and starting the Dashboard.

For machine-readable output, use the global `--json` option before the subcommand:

```bash
python main.py --json factories
```

## Web Dashboard V5

Start:

```bash
python main.py serve
```

The current Dashboard includes:

- Core status and factory overview.
- Factory details, health, examples, and templates.
- JSON input through paste/upload/example workflows.
- Specification validation and diagnosis.
- Supported automatic repair workflows.
- Generation job tracking.
- Job details and ZIP download for supported outputs.
- English and Arabic interface modes, including right-to-left layout.
- Theme and usability features documented in the V5 implementation report.

The Dashboard uses the standard-library HTTP server in the current implementation. It does not require a separate web framework.

## Authentication and local scope

The server binds to loopback by default. The printed URL includes a per-launch token in the URL fragment. API calls require the token header. The implementation also includes request-size limits, Host-header checks for loopback use, a restrictive Content Security Policy, and a static-file allowlist.

These controls reduce exposure for local use; they do not turn the Dashboard into a hardened multi-user service.

## Current limitations

- No user accounts or role-based permissions.
- No job cancellation or deletion workflow.
- Active jobs are polled by the browser rather than delivered through push updates.
- Internal `/api/*` routes are Dashboard implementation details and are not yet a stable external REST API.
- The Demo Factory's legacy output path can prevent ZIP download.

A future external API should define versioning, authentication, authorization, rate limits, audit logging, and compatibility guarantees separately.
