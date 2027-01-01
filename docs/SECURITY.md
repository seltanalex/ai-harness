# Security Policy

## Supported security posture

V5.1 is a local development and administration tool. It is not currently designed as a public multi-user service or as a sandbox for untrusted code.

## Important risks

### Factories execute code

A factory is started as a local process. It may inherit the operating-system permissions of the user running the Harness. Process separation is not equivalent to sandboxing.

Only install and run factories from sources you trust. Review their code, dependencies, manifests, and install scripts.

### Dashboard exposure

The Dashboard is intended to bind to loopback. Do not expose it directly to the internet or an untrusted LAN. Do not share the per-launch token URL.

The current token mechanism is not a substitute for user accounts, role-based authorization, TLS termination, audit trails, or production deployment controls.

### Secrets

- Never commit `.env` files, API keys, access tokens, private keys, or customer credentials.
- Use environment variables or a dedicated secrets manager for runtime secrets.
- Keep `.env.example` files limited to variable names and safe placeholders.
- Redact logs before sharing bug reports.

### Generated code

Generated projects are code, not automatically safe applications. Review dependencies, generated routes, authentication, authorization, input validation, CORS, and deployment settings before production use.

### Dependencies and supply chain

- Declare dependencies.
- Prefer pinned or bounded versions appropriate to the project.
- Review package provenance and known vulnerabilities.
- Avoid install scripts that download and execute opaque remote content.
- Preserve third-party license and notice files.

## Reporting a vulnerability

Do not publish details of an unpatched vulnerability in a public issue.

Until a private security contact is configured, contact the repository owner through GitHub's private vulnerability reporting feature if it is enabled for the repository. If it is not enabled, use a private communication channel with the maintainer and include:

- A concise description and impact.
- Affected version/commit.
- Reproduction steps or proof of concept.
- Suggested mitigation, if known.

Do not include real secrets or personal/customer data in the report.

## Security roadmap

Recommended future controls include factory allowlists, per-factory permissions, process timeouts, resource limits, filesystem boundaries, signed packages, dependency scanning, audit events, and a dedicated sandbox/runtime adapter.
