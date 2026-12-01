# AI Usage Limits (`ai-usage`)

Tracks AI tool plan usage limits (Claude, ChatGPT/Codex, Antigravity, OpenCode Go, and Grok Build) across chats in an Imbue Studio workspace, shows when each limit resets, and credits usage increases to the chats that were working at the time.

Rehomed from `imbue-ai/default-workspace-template#1161` / `#1167` as a standalone external-repo app with fresh git history, zero monorepo Python dependencies, and without the in-chat notes (`system/apps/chat/` app-notes) changes.

## Architecture

- **Backend (`src/ai_usage/`):** Synchronous Flask + Werkzeug app served on `AI_USAGE_PORT` (default `8517`).
  - `providers/`: Per-provider credential discovery, usage API queries, and limit parsing (`claude`, `codex`, `antigravity`, `opencode_go`).
  - `usage.py`: Background poller (every 5 minutes, plus on-demand via `POST /api/check` and chat activity via `POST /api/activity`), `mngr list` / `mngr transcript` polling, and per-chat / per-turn usage attribution.
  - `claude_p.py`: Self-contained `claude -p` helper for short prompt labels.
  - `runner.py`: HTTP routes (`/`, `/health`, `/api/usage`, `/api/check`, `/api/activity`, `/assets/*`, `/_static/*`, `/_csp-report`) and CSP enforcement.
  - `models.py`: Local `FrozenModel` base class (Pydantic v2, no `imbue-common` dependency).
- **Frontend (`src/ai_usage/assets/`):** Plain HTML/CSS/ESM JS served directly by Flask; serves shell modules (`app_contract.js`, `context_menu.js`) from the workspace shell when present.
- **State:** Append-only JSONL files under `AI_USAGE_DATA_DIR` (default `data/.apps/ai-usage`).

## Setup in a workspace

1. Clone this repo to `.external_worktrees/ai-usage/`.
2. Install the CLI entry point into `/home/user/.local/bin/ai-usage`:
   ```bash
   HOME=/home/user uv tool install -e /home/user/workspace/.external_worktrees/ai-usage --reinstall
   ```
3. Copy `workspace/supervisord/ai-usage.conf` to `system/supervisord.conf.d/ai-usage.conf`, then reload supervisord:
   ```bash
   supervisorctl reread && supervisorctl update
   ```
4. *(Optional, sharper Claude turn attribution)* Add hooks in `.claude/settings.json` for `UserPromptSubmit`, `Stop`, and `PostToolUse` pointing at `/home/user/workspace/.external_worktrees/ai-usage/hooks/report_chat_activity.sh` (`prompt`, `stop`, `tool`). Without hooks, the app still tracks all four providers via `mngr list` and `mngr transcript`.

## Tests

```bash
uv run --project .external_worktrees/ai-usage pytest .external_worktrees/ai-usage
```
