# SECURITY.md — Permissions, Privacy & Boundaries

- **Additional spending limit**: INR 0 (enforced in GUARDIAN & central config).
- **Local IPC**: FastAPI binds strictly to `127.0.0.1` (never `0.0.0.0`), protected by a cryptographically random token in `.itachi_token` (gitignored).
- **Secret redaction**: GUARDIAN scrubs API key/token patterns from audit logs and tool payloads.
- **Prompt-injection protection**: External/untrusted text is tagged `untrusted=True`. Attempts to override permissions, raise spending limits, or trigger privileged actions from untrusted content are blocked and logged.
- **Approval gating**: Consequential actions (`send_email`, `publish_video`, `delete_file`, `push_git`, `spend_money`, `change_security`, `install_privileged`) require explicit owner approval matching the exact action and target.
- **Emergency stop**: Instant global kill switch pauses queued/running tasks immediately without depending on cloud inference.
- **Privacy**: No continuous screenshot uploads, no raw audio retention, no hidden browser data scraping.
