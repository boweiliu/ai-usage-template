# AI Usage Limits changelog

## 2026-12-01 — Standalone template release

- Adapted from Olivia ([@OliviaG1](https://github.com/OliviaG1))'s original AI Usage Limits PRs ([imbue-ai/default-workspace-template#1161](https://github.com/imbue-ai/default-workspace-template/pull/1161) and [#1167](https://github.com/imbue-ai/default-workspace-template/pull/1167)).
- Removed the in-chat notes feature (`chat_updates.py`, `/api/settings`, UI toggle, and `system/apps/chat/` modifications) so the app stays decoupled from the chat app.
- Removed monorepo Python dependencies (`app-schema`, `imbue-common`, unused `flask-sock`) in favor of pure PyPI dependencies (`flask`, `loguru`, `pydantic`, `werkzeug`).
- Fixed ChatGPT (Codex) credential lookup to use Studio's `labels.account` account ID before falling back to shared `~/.codex/auth.json`.
- Made the web UI mobile-responsive across phone, tablet, and desktop viewports with unstretched SVG step charts.
- Added Grok Build subscription usage tracking (xAI OAuth in `pi-coding` / Grok CLI with automatic token refresh).
- Configured on port `8517` (`AI_USAGE_PORT`).
