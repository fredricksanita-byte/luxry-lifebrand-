"""Optional LLM interface — modular, disabled by default.

V1 ships with rule-based scoring and messaging. This module defines a clean
seam so a Claude/OpenAI API can be added later WITHOUT touching the rest of the
codebase. It sends nothing anywhere unless a key is explicitly configured.

Security: no lead data leaves the machine unless ``enabled`` is True, which
requires the user to have set an API key on purpose.
"""

from __future__ import annotations

import os


class LLMClient:
    """A no-op-by-default LLM seam.

    ``enabled`` is only True when an API key is present. Even then, the concrete
    network call is intentionally left unimplemented in V1 — the method raises
    so the caller cleanly falls back to rule-based output. Wire the real request
    in ``write_follow_up`` when integrating.
    """

    def __init__(self, provider: str | None = None, api_key: str | None = None):
        self.provider = provider or os.getenv("LEAD_ENGINE_LLM_PROVIDER", "")
        self.api_key = api_key or os.getenv("LEAD_ENGINE_LLM_API_KEY", "")

    @property
    def enabled(self) -> bool:
        return bool(self.provider and self.api_key)

    def write_follow_up(self, variant: str, facts: dict) -> str:
        """Generate a follow-up message from a fact dict.

        Not implemented in V1. Raising here causes ``messaging.generate_message``
        to fall back to the rule-based template. When integrating a provider,
        build a prompt from ``facts`` only (never the full record), enforce the
        same guardrails documented in ``messaging.py``, and return the text.
        """
        raise NotImplementedError(
            "LLM message generation is not wired in V1. "
            "Configure a provider and implement this method to enable it."
        )


def get_client() -> LLMClient:
    """Factory used by the app. Returns a disabled client unless configured."""
    return LLMClient()
