# JeevaRoute AI 6.0.2 — Protected demo reset

## User-facing change
- The `Safe shelters` page no longer exposes a destructive `Reset demo data` control.
- It now shows a harmless `Refresh data` action.
- A footer `Administrator tools` panel is hidden unless server-side reset access is explicitly enabled.

## Server-side protection
The reset endpoint is disabled by default. `POST /api/reset-demo` returns `404` unless both server settings are present:

- `DEMO_RESET_ENABLED=true`
- `DEMO_RESET_TOKEN` contains a random secret of at least 32 characters.

When enabled, the panel prompts for the token and sends it in the `X-Admin-Token` header. The server validates it using a constant-time comparison. The token is never returned by `/api/admin/status`.

Generate a token locally with:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep reset disabled on the public hackathon deployment unless an administrator specifically needs it. If temporarily enabled, disable it again and remove the token after use. This is a shared-secret admin gate for a prototype, not a substitute for full user accounts, roles, audit controls or production access management.

## Files changed
- `app.py`
- `security.py` (new)
- `templates/index.html`
- `static/app.js`
- `static/styles.css`
- `.env.example`
- `README.md`
- `UPGRADE_NOTES.md`
- `TEST_REPORT.md`
- `tests/test_admin_security.py` (new)

## Validation
24 automated unit tests passed. Python compilation and HTML parsing passed. The full Flask HTTP endpoint should be smoke-tested in the deployment environment after installing project dependencies.
