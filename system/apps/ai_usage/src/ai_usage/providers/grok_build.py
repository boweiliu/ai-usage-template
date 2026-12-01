"""Grok Build (xAI subscription in pi-coding / Grok CLI): where it reports usage, and its layouts.

Uses the xAI OAuth sign-in stored by pi-coding (``~/.pi/agent/auth.json`` or a Studio account's
``auth.json``) or Grok CLI (``~/.grok/auth.json``)::

    {"xai": {"type": "oauth", "access": "...", "refresh": "...", "expires": 1796...}}

Queries ``GET https://cli-chat-proxy.grok.com/v1/billing?format=credits&includeUsage=true``.
Verified against a live reply::

    {"config": {
        "currentPeriod": {"type": "USAGE_PERIOD_TYPE_WEEKLY", "start": "...", "end": "..."},
        "creditUsagePercent": 1.0,
        "productUsage": [{"product": "Api", "usagePercent": 1.0}],
        "isUnifiedBillingUser": true,
        "billingPeriodStart": "...", "billingPeriodEnd": "..."
    }}

When usage is 0%, proto3 omits ``creditUsagePercent``, so a response with ``currentPeriod``
(or ``isUnifiedBillingUser``) and no ``creditUsagePercent`` is treated as 0%.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from loguru import logger

from ai_usage import provider as base
from ai_usage.provider import Limit, UsageProvider

SHARED_ACCOUNT = "xai"
XAI_CLIENT_ID = "b1a00492-073a-47ea-816f-4c329264a828"
XAI_TOKEN_URL = "https://auth.x.ai/oauth2/token"
REFRESH_SKEW_MS = 300_000
DEFAULT_TOKEN_LIFETIME_SECONDS = 3600

PERIOD_LABELS = {
    "USAGE_PERIOD_TYPE_WEEKLY": ("weekly", "Weekly"),
    "USAGE_PERIOD_TYPE_MONTHLY": ("monthly", "Monthly"),
    "USAGE_PERIOD_TYPE_DAILY": ("daily", "Daily"),
}


def _shared_auth_paths() -> list[Path]:
    homes = [Path("/home/user"), Path.home()]
    paths: list[Path] = []
    seen: set[Path] = set()
    for home in homes:
        for rel in (Path(".pi") / "agent" / "auth.json", Path(".grok") / "auth.json"):
            candidate = home / rel
            if candidate not in seen:
                seen.add(candidate)
                paths.append(candidate)
    return paths


def _has_xai_auth(path: Path) -> bool:
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    xai = data.get("xai") if isinstance(data, dict) else None
    if not isinstance(xai, dict):
        return False
    return bool(
        (isinstance(xai.get("access"), str) and xai["access"])
        or (isinstance(xai.get("refresh"), str) and xai["refresh"])
    )


def parse_grok_build_limits(raw: dict[str, Any]) -> list[Limit]:
    """The limits Grok Build's billing endpoint reports (weekly unified pool or legacy monthly)."""
    config = raw.get("config")
    if not isinstance(config, dict):
        return []
    limits: list[Limit] = []
    current_period = config.get("currentPeriod")
    if isinstance(current_period, dict):
        period_type = str(current_period.get("type") or "")
        key, label = PERIOD_LABELS.get(period_type, ("period", "Current period"))
        raw_pct = config.get("creditUsagePercent")
        percent = float(raw_pct) if isinstance(raw_pct, (int, float)) else 0.0
        resets_at = current_period.get("end") or config.get("billingPeriodEnd")
        limits.append(
            Limit(
                key=key,
                label=label,
                percent=percent,
                resets_at=resets_at if isinstance(resets_at, str) else None,
            )
        )
    else:
        monthly_limit = config.get("monthlyLimit")
        used = config.get("used")
        limit_val = monthly_limit.get("val") if isinstance(monthly_limit, dict) else None
        used_val = used.get("val") if isinstance(used, dict) else 0
        if isinstance(limit_val, (int, float)) and limit_val > 0:
            pct = (
                float(used_val) / float(limit_val) * 100.0
                if isinstance(used_val, (int, float))
                else 0.0
            )
            resets_at = config.get("billingPeriodEnd")
            limits.append(
                Limit(
                    key="monthly",
                    label="Monthly",
                    percent=round(pct, 2),
                    resets_at=resets_at if isinstance(resets_at, str) else None,
                )
            )
        elif config.get("isUnifiedBillingUser"):
            raw_pct = config.get("creditUsagePercent")
            percent = float(raw_pct) if isinstance(raw_pct, (int, float)) else 0.0
            resets_at = config.get("billingPeriodEnd")
            limits.append(
                Limit(
                    key="weekly",
                    label="Weekly",
                    percent=percent,
                    resets_at=resets_at if isinstance(resets_at, str) else None,
                )
            )

    on_demand_cap = config.get("onDemandCap")
    on_demand_used = config.get("onDemandUsed")
    cap_val = on_demand_cap.get("val") if isinstance(on_demand_cap, dict) else None
    od_used_val = on_demand_used.get("val") if isinstance(on_demand_used, dict) else 0
    if isinstance(cap_val, (int, float)) and cap_val > 0:
        pct = (
            float(od_used_val) / float(cap_val) * 100.0
            if isinstance(od_used_val, (int, float))
            else 0.0
        )
        resets_at = config.get("billingPeriodEnd")
        limits.append(
            Limit(
                key="on_demand",
                label="Extra usage",
                percent=round(pct, 2),
                resets_at=resets_at if isinstance(resets_at, str) else None,
            )
        )
    return limits


def grok_build_account(account: str | None) -> str | None:
    """Matches a pi-coding chat whose account holds xAI OAuth, or an unlabelled chat when shared xAI auth exists."""
    if account:
        if _has_xai_auth(base.ACCOUNTS_DIR / account / "auth.json"):
            return account
        return None
    if any(_has_xai_auth(p) for p in _shared_auth_paths()):
        return SHARED_ACCOUNT
    return None


def discover_grok_build_accounts() -> list[tuple[str, str]]:
    """Any xAI/Grok Build OAuth sign-ins on disk, even if no Studio chat is labelled with them yet."""
    found: list[tuple[str, str]] = []
    if base.ACCOUNTS_DIR.is_dir():
        for auth_file in sorted(base.ACCOUNTS_DIR.glob("*/auth.json")):
            if _has_xai_auth(auth_file):
                account_id = auth_file.parent.name
                found.append((account_id, account_id))
    # Only surface the shared ~/.pi/agent/auth.json fallback when no Studio account holds xAI auth,
    # otherwise the same Grok Build subscription shows up twice.
    if not found and any(_has_xai_auth(p) for p in _shared_auth_paths()):
        found.append((SHARED_ACCOUNT, "xAI (pi-coding)"))
    return found


def grok_build_credentials_paths(account: str) -> list[Path]:
    if account == SHARED_ACCOUNT:
        return _shared_auth_paths()
    return [base.ACCOUNTS_DIR / account / "auth.json"]


def grok_build_headers(credentials: dict[str, Any]) -> dict[str, str]:
    return {
        "Accept": "application/json",
        "x-xai-token-auth": "xai-grok-cli",
    }


def grok_build_needs_refresh(credentials: dict[str, Any]) -> bool:
    xai = credentials.get("xai")
    if not isinstance(xai, dict):
        return False
    refresh = xai.get("refresh")
    if not isinstance(refresh, str) or not refresh:
        return False
    expires = xai.get("expires")
    if not isinstance(expires, (int, float)):
        return False
    return time.time() * 1000 >= float(expires)


def refresh_grok_build_credentials(
    account: str, credentials: dict[str, Any]
) -> dict[str, Any] | None:
    """Refresh an expired xAI OAuth access token via auth.x.ai and persist it back to auth.json."""
    xai = credentials.get("xai")
    if not isinstance(xai, dict):
        return None
    refresh_token = xai.get("refresh")
    if not isinstance(refresh_token, str) or not refresh_token:
        return None

    form = urllib.parse.urlencode(
        {
            "grant_type": "refresh_token",
            "client_id": XAI_CLIENT_ID,
            "refresh_token": refresh_token,
        }
    ).encode()
    req = urllib.request.Request(
        XAI_TOKEN_URL,
        data=form,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "ai-usage-limits/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            body = json.loads(response.read().decode())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        logger.warning("Could not refresh xAI OAuth token: {}", error)
        return None

    access = body.get("access_token") if isinstance(body, dict) else None
    if not isinstance(access, str) or not access:
        return None
    new_refresh = body.get("refresh_token")
    if not isinstance(new_refresh, str) or not new_refresh:
        new_refresh = refresh_token
    expires_in = body.get("expires_in")
    lifetime = (
        float(expires_in)
        if isinstance(expires_in, (int, float)) and expires_in > 0
        else float(DEFAULT_TOKEN_LIFETIME_SECONDS)
    )
    new_xai = {
        "type": "oauth",
        "access": access,
        "refresh": new_refresh,
        "expires": int(time.time() * 1000 + lifetime * 1000 - REFRESH_SKEW_MS),
    }

    updated = dict(credentials)
    updated["xai"] = new_xai
    for path in grok_build_credentials_paths(account):
        if _has_xai_auth(path):
            try:
                existing = json.loads(path.read_text())
                if isinstance(existing, dict):
                    existing["xai"] = new_xai
                    tmp = path.with_suffix(".json.tmp")
                    tmp.write_text(json.dumps(existing, indent=2) + "\n")
                    os.chmod(tmp, 0o600)
                    tmp.replace(path)
                    updated = existing
            except (OSError, json.JSONDecodeError) as error:
                logger.warning("Could not save refreshed xAI token to {}: {}", path, error)
            break
    return updated


PROVIDER = UsageProvider(
    agent_type="pi-coding",
    source_prefix="grok-build",
    label="Grok Build",
    usage_url="https://cli-chat-proxy.grok.com/v1/billing?format=credits&includeUsage=true",
    usage_page="https://grok.com/dashboard/usage",
    account_key=grok_build_account,
    credentials_paths=grok_build_credentials_paths,
    token_path=("xai", "access"),
    request_headers=grok_build_headers,
    parse_limits=parse_grok_build_limits,
    read_plan=base.no_plan,
    discover_accounts=discover_grok_build_accounts,
    needs_refresh=grok_build_needs_refresh,
    refresh_credentials=refresh_grok_build_credentials,
)
