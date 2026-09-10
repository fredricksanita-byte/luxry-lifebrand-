"""Configuration loading.

All tunable values live in ``config.yaml``. This module loads that file and
exposes it as a plain dict. Nothing else in the codebase should hard-code a
scoring weight, threshold, or window.
"""

from __future__ import annotations

import os
from functools import lru_cache

import yaml

_DEFAULT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml"
)


@lru_cache(maxsize=8)
def load_config(path: str | None = None) -> dict:
    """Load and cache the YAML configuration.

    Falls back to sensible built-in defaults if the file is missing so the
    application never crashes on a bad path.
    """
    path = path or _DEFAULT_PATH
    if not os.path.exists(path):
        return _defaults()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
    except Exception:
        return _defaults()
    # Merge over defaults so a partial config file still works.
    merged = _defaults()
    _deep_update(merged, cfg)
    return merged


def _deep_update(base: dict, incoming: dict) -> dict:
    for key, val in incoming.items():
        if isinstance(val, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], val)
        else:
            base[key] = val
    return base


def _defaults() -> dict:
    """Built-in defaults, mirroring config.yaml, used only as a safety net."""
    return {
        "intent_weights": {
            "base": 0,
            "recent_inquiry": 2,
            "recent_response": 2,
            "requested_showing": 3,
            "explicit_timeframe": 2,
            "financing_info": 1,
            "property_specific": 2,
            "recent_engagement": 1,
            "no_response_30": -1,
            "no_response_90": -2,
            "old_incomplete": -1,
        },
        "opportunity": {
            "base_score": 4,
            "seller_bonus": 2,
            "investor_bonus": 1,
            "buyer_bonus": 0,
            "timeframe_soon_bonus": 2,
            "timeframe_mid_bonus": 1,
            "completeness_bonus": 1,
            "value_tiers": [
                {"min": 1500000, "points": 3},
                {"min": 750000, "points": 2},
                {"min": 350000, "points": 1},
                {"min": 0, "points": 0},
            ],
        },
        "priority_thresholds": {
            "A_min_intent": 8,
            "B_min_intent": 6,
            "C_min_intent": 3,
        },
        "windows": {
            "recent_inquiry_days": 14,
            "recent_response_days": 14,
            "recent_engagement_days": 21,
            "near_term_days": 45,
            "mid_term_days": 120,
            "dormant_days": 45,
            "stale_days": 180,
        },
        "follow_up_windows": {
            "A_days": 0,
            "B_days": 3,
            "C_days": 14,
            "D_days": 30,
        },
        "report": {
            "top_opportunities": 25,
            "reactivation_count": 15,
        },
        "do_not_contact_statuses": [
            "closed",
            "lost",
            "dead",
            "invalid",
            "do not contact",
            "do-not-contact",
            "dnc",
            "unsubscribed",
            "opted out",
            "opted-out",
        ],
    }
