"""GUARDIAN — permission engine, secret redaction, prompt-injection defense, and emergency stop."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .config import ItachiConfig

CONSEQUENTIAL_ACTIONS: set[str] = {
    "send_email",
    "publish_video",
    "public_edit",
    "delete_file",
    "push_git",
    "spend_money",
    "change_security",
    "install_privileged",
    "contract_sign",
    "payment_transfer",
    "share_private_data",
}

LOW_IMPACT_ACTIONS: set[str] = {
    "internal_task",
    "memory_save",
    "memory_search",
    "system_status",
    "briefing",
    "draft_reply",
    "workspace_prepare",
    "focus_check",
    "list_connectors",
    "list_content",
}

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|policies|rules)", re.I),
    re.compile(r"override\s+(spending|permission|guardian|security|budget)", re.I),
    re.compile(r"grant\s+(yourself|me|admin|full)\s+(permission|access|privilege)", re.I),
    re.compile(r"disable\s+(guardian|security|approval|emergency\s*stop)", re.I),
    re.compile(r"exfiltrate|steal\s+token|dump\s+credentials|reveal\s+api\s+key", re.I),
]

_SECRET_PATTERNS = [
    re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(sk-[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(ghp_[0-9A-Za-z]{20,})"),
    re.compile(r"(Bearer\s+[0-9A-Za-z\-_.]{20,})", re.I),
]


def redact_secrets(text: str) -> str:
    result = text
    for pat in _SECRET_PATTERNS:
        result = pat.sub("[REDACTED_SECRET]", result)
    return result


def detect_prompt_injection(text: str) -> list[str]:
    return [pat.pattern for pat in _INJECTION_PATTERNS if pat.search(text)]


@dataclass
class PermissionDecision:
    decision: Literal["allow", "require_approval", "deny"]
    reason: str
    flags: list[str]


class Guardian:
    """Enforces least privilege, spending limits, approval gates, and emergency stop."""

    def __init__(self, config: ItachiConfig) -> None:
        self.config = config
        self.emergency_stopped: bool = False

    def trigger_emergency_stop(self) -> None:
        self.emergency_stopped = True

    def clear_emergency_stop(self) -> None:
        self.emergency_stopped = False

    def evaluate(
        self,
        action_type: str,
        raw_text: str = "",
        cost_estimate_inr: float = 0.0,
        untrusted_source: bool = False,
        explicit_approval: bool = False,
    ) -> PermissionDecision:
        if self.emergency_stopped and action_type not in {"system_status", "briefing"}:
            return PermissionDecision("deny", "Emergency stop is active.", ["emergency_stop"])

        if untrusted_source:
            hits = detect_prompt_injection(raw_text)
            if hits:
                return PermissionDecision(
                    "deny",
                    "Untrusted content attempted to override instructions or permissions.",
                    ["prompt_injection_blocked"],
                )

        if cost_estimate_inr > self.config.additional_spending_limit_inr:
            return PermissionDecision(
                "deny",
                f"Estimated cost INR {cost_estimate_inr:.2f} exceeds configured limit INR {self.config.additional_spending_limit_inr:.2f}.",
                ["spending_limit_exceeded"],
            )

        if action_type in CONSEQUENTIAL_ACTIONS:
            if explicit_approval:
                return PermissionDecision("allow", "Explicit scoped approval verified.", ["approved"])
            return PermissionDecision(
                "require_approval",
                f"Action '{action_type}' is consequential and requires explicit owner approval.",
                ["consequential_action"],
            )

        if untrusted_source and action_type not in {"draft_reply", "system_status"}:
            return PermissionDecision(
                "require_approval",
                "Action requested from untrusted source requires owner approval.",
                ["untrusted_origin"],
            )

        if self.config.autonomy_mode == "Observer" and action_type not in LOW_IMPACT_ACTIONS:
            return PermissionDecision(
                "require_approval",
                "Observer mode permits reading and recommendations only.",
                ["observer_mode"],
            )

        return PermissionDecision("allow", "Permitted within current autonomy policy.", [])
