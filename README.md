<p align="center">
  <img alt="AI Usage Limits" src="template.svg" width="480">
</p>

# AI Usage Limits

<p align="center">
  <a href="https://studio.imbue.com/open?git_url=https://github.com/boweiliu/ai-usage-template"><img alt="Open in Imbue Studio" height="64" src="https://img.shields.io/badge/Open%20in%20Imbue%20Studio-D8D1C0?style=for-the-badge"></a>
</p>

Didn't work? Create a Studio workspace and paste this to your agent:
` /use-template https://github.com/boweiliu/ai-usage-template`

## Why you care

Tracks AI tool plan usage limits and per-chat attribution across Claude, ChatGPT (Codex), Antigravity, OpenCode Go, and Grok Build.

When you run several chats across different AI subscriptions, it is easy to burn through a 5-hour or weekly cap without realizing which chat caused it or when the window resets. **AI Usage Limits** puts every active limit, reset countdown, and per-chat usage timeline on one mobile-responsive dashboard in your Studio workspace.

## How to use it

1. Open **AI Usage Limits** from the Studio desktop launcher (served on port `8517` by the `ai-usage` program).
2. Read the **All usage limits** overview card at the top for every signed-in provider's current percentage, Studio-vs-elsewhere split, and reset time.
3. Expand any provider section (**Claude**, **ChatGPT (Codex)**, **Antigravity**, **OpenCode Go**, **Grok Build**) to filter the step chart and turn-by-turn **What used it** log by chat, inspect past reset windows, or view the raw API reading.
4. Click **Check now** (`POST /api/check`) for an immediate refresh; the background poller also checks every 5 minutes automatically.

### Keeping this app in its own separate repo after installing

The published template bundles the app under `system/apps/ai_usage/` so it boots immediately. To keep the app in its own git repository with separate history (no workspace template commits):

1. Copy `system/apps/ai_usage/` into `.external_worktrees/ai-usage/` (package at the root, `app.toml`, `hooks/`, `src/`, `docs/`, `changelog/`).
2. Initialize a fresh repo: `git -C .external_worktrees/ai-usage init -b main && git -C .external_worktrees/ai-usage add -A && git -C .external_worktrees/ai-usage commit -m "Initial commit"`. Do not copy `.git` or merge workspace history into it.
3. *(Optional)* Create your own private GitHub repo and push `main` through the latchkey gateway.
4. Wire config only: install with `HOME=/home/user uv tool install -e /home/user/workspace/.external_worktrees/ai-usage --reinstall`, update `system/supervisord.conf.d/ai-usage.conf` to point `--manifest .external_worktrees/ai-usage/app.toml` and `exec env AI_USAGE_PORT=8517 /home/user/.local/bin/ai-usage`, then run `supervisorctl reread && supervisorctl update`.
5. Remove the bundled copy from the workspace tree: `git rm -r system/apps/ai_usage && git commit -m "Move ai-usage app to external worktree"`.
6. Verify separation: `git -C .external_worktrees/ai-usage log --oneline` lists only your app's commits, `ls system/apps/ai_usage` fails, and `curl -sf http://127.0.0.1:8517/health` returns `{"status":"ok"}`.

## Ideas for making it yours

- Add another provider module under `src/ai_usage/providers/` (for example Cursor, Windsurf, or OpenRouter credit balance) and register it in `ALL_PROVIDERS`.
- Wire up the optional Claude activity hooks (`hooks/report_chat_activity.sh`) in `.claude/settings.json` for sharper per-turn attribution on Claude chats.
- Add threshold alerts (e.g., send a Studio notification when any 5-hour or weekly pool crosses 80%).
- Export daily or weekly CSV/JSON rollups from `data/.apps/ai-usage/readings.jsonl` to compare spend across providers over time.
- Customize the polling interval (`SCHEDULED_READING_SECONDS`) or turn-summary model in `src/ai_usage/usage.py`.

## Credits

Originally built by Olivia ([@OliviaG1](https://github.com/OliviaG1)) in [imbue-ai/default-workspace-template#1161](https://github.com/imbue-ai/default-workspace-template/pull/1161) (with follow-up [#1167](https://github.com/imbue-ai/default-workspace-template/pull/1167)). This standalone template removes monorepo Python dependencies and the chat-app modifications, fixes ChatGPT (Codex) Studio account-ID lookup, adds mobile-responsive layouts, and adds Grok Build (`pi-coding` xAI OAuth) tracking.

## What this is

This repository is a published **Imbue Studio template**: a clean, bootable
snapshot of what an agent built, ready to adapt into your own. It is NOT the
generic workspace template -- it is this specific project.

[`template.md`](template.md) is the full manifest -- what it is, how it
works, what it needs to run, and what to adapt -- with the
machine-readable half (recipe, requirements, and the environment it needs
installed) in [`template.toml`](template.toml).
