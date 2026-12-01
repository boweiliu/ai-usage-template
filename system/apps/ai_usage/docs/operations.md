# Operations and Design Notes

## Runtime layout

- **Repo clone:** `/home/user/workspace/.external_worktrees/ai-usage/`
- **Installed binary:** `/home/user/.local/bin/ai-usage` (editable install via `HOME=/home/user uv tool install -e /home/user/workspace/.external_worktrees/ai-usage --reinstall`)
- **Supervisord config:** `system/supervisord.conf.d/ai-usage.conf` (`program:ai-usage`)
- **Logs:** `/var/log/supervisor/ai-usage-stdout.log` and `/var/log/supervisor/ai-usage-stderr.log`
- **Data dir:** `data/.apps/ai-usage/` (overridable via `AI_USAGE_DATA_DIR`):
  - `readings.jsonl`: raw provider usage readings and parsed limits
  - `activity.jsonl`: chat activity events (from `mngr list` polling and optional Claude hooks)
  - `summaries.jsonl`: cached short prompt summaries
- **Port:** `8517` (overridable via `AI_USAGE_PORT`)

## Day-two checks

- Health probe: `curl -sf http://127.0.0.1:8517/health`
- Force immediate reading: `curl -sf -X POST http://127.0.0.1:8517/api/check | jq '.sources | length'`
- Restart service: `supervisorctl restart ai-usage`
- Reload after editing `ai-usage.conf`: `supervisorctl reread && supervisorctl update`

## Credentials read on disk (read-only)

- Claude: `/home/user/.minds/accounts/<account>/.credentials.json`
- Codex: `/home/user/.minds/accounts/<account>/auth.json`, `/home/user/.codex/auth.json`
- Antigravity: `/home/user/.minds/accounts/<account>/.gemini/antigravity-cli/antigravity-oauth-token`, `~/.gemini/antigravity-cli/antigravity-oauth-token`
- OpenCode Go: `/home/user/.minds/accounts/index.json`, `/home/user/.minds/accounts/<account>/auth.json`
- Grok Build: `/home/user/.minds/accounts/<account>/auth.json` (key `"xai"`), falling back to `/home/user/.pi/agent/auth.json` or `~/.grok/auth.json` (refreshes expired OAuth tokens via `auth.x.ai`)
- Prompt summaries (`claude -p`): `/home/user/workspace/data/.secrets/anthropic.env` or default Claude account config dir

No credentials are written or copied into the repo.

## Deliberate differences from DWT PR #1167

- **No in-chat notes (`system/apps/chat/` modifications):** dropped `chat_updates.py`, `/api/settings`, the "Updates in chat" toggle, and all 14 `system/apps/chat/` edits.
- **Zero monorepo Python deps:** removed `app-schema` (`../../libs/app_schema`), `imbue-common`, and unused `flask-sock`. Uses a local `FrozenModel` (Pydantic v2) and plain Flask JSON responses so the repo locks and installs anywhere from PyPI alone.
- **Port moved from `8080` to `8517`:** avoids colliding with other workspace apps on `8080`.
