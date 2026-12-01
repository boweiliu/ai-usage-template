"""Every AI the tracker knows how to read, one module each.

To add an AI: write ``providers/<name>.py`` that builds a ``PROVIDER`` (see ``claude.py``),
and list it in ``ALL_PROVIDERS`` below. Multiple providers may share one ``agent_type``
(e.g. ``pi-coding`` serves both OpenCode Go and Grok Build); each distinguishes its own
accounts through ``account_key`` and may also discover local sign-ins via ``discover_accounts``.
"""

from ai_usage.provider import UsageProvider
from ai_usage.providers import antigravity, claude, codex, grok_build, opencode_go

ALL_PROVIDERS: tuple[UsageProvider, ...] = (
    claude.PROVIDER,
    codex.PROVIDER,
    antigravity.PROVIDER,
    opencode_go.PROVIDER,
    grok_build.PROVIDER,
)

# First provider registered per agent_type (kept for backwards compatibility).
PROVIDERS: dict[str, UsageProvider] = {}
for _provider in ALL_PROVIDERS:
    PROVIDERS.setdefault(_provider.agent_type, _provider)


def providers_for_agent_type(agent_type: str) -> list[UsageProvider]:
    """Every provider that can match chats running on ``agent_type``, in priority order."""
    return [provider for provider in ALL_PROVIDERS if provider.agent_type == agent_type]
