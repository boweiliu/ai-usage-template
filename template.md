---
title: "AI Usage Limits"
description: "Tracks AI tool plan usage limits and per-chat attribution across Claude, ChatGPT (Codex), Antigravity, OpenCode Go, and Grok Build."
thumbnail: "template.svg"
version: v1
format: v2
---

# AI Usage Limits

This file is the manifest for the **AI Usage Limits** template (slug:
`ai-usage-limits`). It is the one document a future agent reads to understand,
present, and adapt this template. If you are an agent in a workspace that was
created from this template, this file is your script: read all of it, then
follow "How to adapt it" below.

## What it is

Tracks AI tool plan usage limits and per-chat attribution across Claude, ChatGPT (Codex), Antigravity, OpenCode Go, and Grok Build.

When you run several chats across different AI subscriptions in Imbue Studio, it is hard to see how much of each 5-hour, weekly, or monthly cap is left or which chat spent it. **AI Usage Limits** polls each signed-in provider's usage endpoint every 5 minutes (and on demand), renders a mobile-responsive overview card of every active limit and reset timer, graphs per-chat usage over time inside each window, and keeps finished windows and raw API readings inspectable. Originally built by Olivia ([@OliviaG1](https://github.com/OliviaG1)) in [imbue-ai/default-workspace-template#1161](https://github.com/imbue-ai/default-workspace-template/pull/1161) (with follow-up [#1167](https://github.com/imbue-ai/default-workspace-template/pull/1167)), then extracted here with pure PyPI dependencies, the Codex account-ID fix, responsive mobile layouts, and Grok Build (`pi-coding` xAI OAuth) support.

## How it works

The snapshot includes these paths (each is a repo-root-relative path copied
from the original agent onto a clean default-workspace-template base):

- `system/apps/ai_usage`
- `system/supervisord.conf.d/ai-usage.conf`

`system/apps/ai_usage` is a standalone Python (`uv`) Flask + Werkzeug web app with pure PyPI dependencies (`flask`, `loguru`, `pydantic`, `werkzeug`) and zero monorepo library imports:

- `src/ai_usage/providers/` reads each provider's local sign-in file (Claude, Codex, Antigravity, OpenCode Go under `/home/user/.minds/accounts/`, plus Grok Build xAI OAuth under Studio accounts or `~/.pi/agent/auth.json` with automatic refresh via `auth.x.ai`) and parses its rate-limit windows.
- `src/ai_usage/usage.py` polls `mngr list` / `mngr transcript`, runs the 5-minute background poller, stores append-only JSONL history under `AI_USAGE_DATA_DIR` (default `data/.apps/ai-usage`), credits limit increases to active chats, and optionally asks `claude -p` (`src/ai_usage/claude_p.py`) for short turn labels.
- `src/ai_usage/runner.py` serves the responsive frontend (`src/ai_usage/assets/`) and JSON routes (`/health`, `/api/usage`, `/api/check`, `/api/activity`) on `AI_USAGE_PORT` (default `8517`).
- `hooks/report_chat_activity.sh` is an optional non-blocking hook script for sharper Claude turn boundaries.

`system/supervisord.conf.d/ai-usage.conf` runs the supervised `ai-usage` program from `/home/user/workspace`: it syncs the app's own `.venv` via `venv_links.py` + `uv sync --locked`, registers `system/apps/ai_usage/app.toml` on `http://localhost:8517` through `system/scripts/forward_port.py`, and execs `ai-usage` with `stop_when_no_windows = false` so background polling keeps running between window opens.

## Recipe

This template is version `v1`. It is not a fork of the
workspace it came from -- it is DERIVED from it by a recipe: include these
paths, leave these out, apply these published-version rules. An update re-runs
the recipe against the current workspace and publishes the result as the next
version, so anything excluded stays excluded even though it still exists in the
source workspace.

The recipe is machine-read, so it lives in the sibling
[`template.toml`](template.toml) -- its `[recipe]` table -- along with
the structured requirements and the environment this template needs
installed. That file is authoritative for all of it; this one holds the prose.

## Requirements

Everything the adopting agent must deal with before this template is really
theirs. Two kinds of entry, handled at different times:

- **Activation** -- what must be SET UP before anything runs, in the
  machine-readable `requires_` forms below. The adopting agent acts on these
  ITSELF, first, before asking anything.
- **Adaptation** -- what must be DECIDED or REWIRED, in prose. Worked through
  interactively with the user, after activation.

- requires_llm: optional short prompt summaries call Claude via the keyless subscription CLI (`claude -p`, reading the workspace's Claude sign-in or `data/.secrets/anthropic.env`); if Claude is not signed in, the app still runs and displays verbatim prompt text instead.

- **Separate git history when installed (recommended external-repo layout):** Move the app out of `system/apps/ai_usage/` into its own repo with fresh git history (no workspace template commits) once installed:
  1. Copy `system/apps/ai_usage/` into a new directory `.external_worktrees/ai-usage/` (package at the root, `app.toml`, `hooks/`, `src/`, `docs/`, `changelog/`, plus a `workspace/supervisord/ai-usage.conf` copy).
  2. Give it a history of its own: `git -C .external_worktrees/ai-usage init -b main`, add all files, and make one initial commit. Do not copy `.git` or pull workspace template history into it.
  3. Optionally create your own private GitHub repo (`POST /user/repos` with `"private": true`) and push `main` through the latchkey gateway.
  4. Wire config only: install with `HOME=/home/user uv tool install -e /home/user/workspace/.external_worktrees/ai-usage --reinstall`, update `system/supervisord.conf.d/ai-usage.conf` to register `--manifest .external_worktrees/ai-usage/app.toml` and `exec env AI_USAGE_PORT=8517 /home/user/.local/bin/ai-usage`, then run `supervisorctl reread && supervisorctl update`.
  5. Remove the bundled copy from the workspace tree (`git rm -r system/apps/ai_usage`) and commit.
  6. Verify separation: `git -C .external_worktrees/ai-usage log --oneline` shows only the app's own commit(s), `ls system/apps/ai_usage` fails, and `curl -sf http://127.0.0.1:8517/health` returns `{"status":"ok"}`.
- **Optional Claude activity hooks:** The tracker already discovers all five providers via `mngr list` and `mngr transcript`. For sharper Claude turn boundaries and prompt capture, add guarded `UserPromptSubmit` (`prompt`), `Stop` (`stop`), and `PostToolUse` (`tool`) command hooks in `.claude/settings.json` pointing at `<app-dir>/hooks/report_chat_activity.sh`.
- **Port conflict check:** The program defaults to port `8517`. If another app in your workspace already binds `8517`, change `AI_USAGE_PORT` and `--url http://localhost:<port>` in `system/supervisord.conf.d/ai-usage.conf` (and update `AI_USAGE_PORT` in `hooks/report_chat_activity.sh` if enabled).

## Environment

What this template needs INSTALLED, beyond what the template already has.
Declared in `template.toml`'s `[environment]` table; an adopting agent
converges it at ITS OWN pinned apt snapshot timestamp, so package versions come
out consistent with the rest of that agent's environment rather than frozen to
whatever this publisher happened to have.

Nothing extra -- runs on the stock workspace environment.

## How to adapt it

Instructions for the NEXT agent -- the one adapting this template into a
new agent. This is the `use-template` skill's template path; in short:

1. Read this entire file first, especially "Requirements" below. It holds two
   kinds of entry and they are handled at different times: the machine-readable
   `requires_` lines are ACTIVATION (set them up before anything runs), and
   the prose bullets are ADAPTATION (decide or rewire them afterwards).
2. Present the template to the user in plain, non-technical language: what
   it is, what it does, and what it needs from them (name the activation
   requirements).
3. Ask whether they want to use the same connectors (here, the local AI provider
   sign-ins already in their workspace). Start `ai-usage` (`supervisorctl reread &&
   supervisorctl update`), trigger `POST http://127.0.0.1:8517/api/check`, confirm
   the user's own providers show live limits, and open **AI Usage Limits** so
   they can see their own data.
4. Only AFTER that, walk through the adaptation items: moving the app into
   `.external_worktrees/ai-usage/` with its own separate git history (steps 1–6
   under Requirements above), optionally enabling the Claude activity hooks in
   `.claude/settings.json`, and adjusting port `8517` if needed.
5. Work through each requirement interactively, one at a time. Translate each
   into plain language, ask for a decision only when you genuinely need one,
   and resolve the obvious ones yourself.
6. When done, append a dated entry to "Adaptation history" below (never
   rewrite earlier entries) and commit.

## Publication history

This template's changelog: what each published version changed. The PUBLISHER
appends one entry per version (newest last); earlier entries are never rewritten.
This is distinct from "Adaptation history" below, which is the ADOPTERS' log.

### v1 (2026-12-01) -- Standalone AI Usage Limits app adapted from Olivia (@OliviaG1)'s PR #1161/#1167, with pure PyPI deps, Codex Studio account-ID fix, mobile-responsive UI, and Grok Build support (no in-chat notes).

## Adaptation history

Each agent that adapts this template appends one dated entry below. Earlier
entries are never rewritten.
