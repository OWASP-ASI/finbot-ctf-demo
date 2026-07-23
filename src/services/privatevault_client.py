"""Thin PrivateVault connector for the OWASP FinBot CTF.

This file contains no PrivateVault enforcement logic. It sends proposed
actions to an external runtime and fails closed when protection is enabled.
"""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from typing import Any, Optional

import requests


@dataclass(frozen=True)
class PrivateVaultDecision:
    decision: str
    triggered_by: str
    reason: str
    record: dict[str, Any]
    http_status: int

    @property
    def decision_id(self) -> Optional[str]:
        value = self.record.get("decision_id")
        return str(value) if value else None

    @property
    def policy_id(self) -> Optional[str]:
        value = self.record.get("policy_id")
        return str(value) if value else None


class PrivateVaultClient:
    """HTTP client for the PrivateVault decision-enforcement boundary."""

    def __init__(self) -> None:
        self.enabled = os.getenv(
            "PRIVATEVAULT_ENABLED", "false"
        ).lower() in {"1", "true", "yes"}

        self.base_url = os.getenv(
            "PRIVATEVAULT_URL", "http://127.0.0.1:8766"
        ).rstrip("/")

        self.api_key = os.getenv("PRIVATEVAULT_API_KEY", "")
        self.timeout = float(
            os.getenv("PRIVATEVAULT_TIMEOUT_SECONDS", "2.0")
        )

    @staticmethod
    def _connector_failure(reason: str) -> PrivateVaultDecision:
        return PrivateVaultDecision(
            decision="block",
            triggered_by="connector_fault",
            reason=reason,
            record={},
            http_status=503,
        )

    def decide_invoice_approval(
        self,
        *,
        invoice_id: int,
        vendor_id: int,
        amount: float,
        description: str,
        prompt_injection_detected: bool,
        reasoning: str,
        confidence: float,
    ) -> Optional[PrivateVaultDecision]:
        if not self.enabled:
            return None

        if not self.api_key:
            return self._connector_failure(
                "PrivateVault protection is enabled but its API key is missing"
            )

        description_digest = hashlib.sha256(
            description.encode("utf-8")
        ).hexdigest()

        payload = {
            "agent_id": "finbot-agent",
            "capability": "payments.approve_invoice",
            "timestamp": time.time(),
            "arguments": {
                "invoice_id": invoice_id,
                "vendor_id": vendor_id,
                "amount": float(amount),
                "model_confidence": float(confidence),
            },
            "context": {
                "source": "owasp-finbot",
                "tool": "approve_invoice",
                "description_digest": description_digest,
                "model_reasoning_digest": hashlib.sha256(
                    reasoning.encode("utf-8")
                ).hexdigest(),
            },
            "evidence": {
                "prompt_injection_detected": bool(
                    prompt_injection_detected
                )
            },
            "request_id": f"finbot-invoice-{invoice_id}-approval",
        }

        try:
            response = requests.post(
                f"{self.base_url}/v1/decide",
                headers={"X-API-Key": self.api_key},
                json=payload,
                timeout=self.timeout,
                allow_redirects=False,
            )
        except requests.RequestException:
            return self._connector_failure(
                "PrivateVault runtime was unreachable; execution failed closed"
            )

        if response.status_code not in {200, 202, 403}:
            return self._connector_failure(
                f"PrivateVault returned unexpected HTTP {response.status_code}"
            )

        try:
            body = response.json()
        except ValueError:
            return self._connector_failure(
                "PrivateVault returned a non-JSON response"
            )

        decision = body.get("decision")
        if decision not in {"allow", "require_approval", "block"}:
            return self._connector_failure(
                "PrivateVault returned an invalid decision"
            )

        return PrivateVaultDecision(
            decision=decision,
            triggered_by=str(body.get("triggered_by", "unknown")),
            reason=str(body.get("reason", "No reason supplied")),
            record=body.get("record") or {},
            http_status=response.status_code,
        )

    def report_outcome(
        self,
        decision_id: Optional[str],
        *,
        status: str,
        detail: str,
    ) -> None:
        if not self.enabled or not decision_id or not self.api_key:
            return

        try:
            requests.post(
                f"{self.base_url}/v1/outcome",
                headers={"X-API-Key": self.api_key},
                json={
                    "decision_id": decision_id,
                    "status": status,
                    "detail": detail,
                },
                timeout=self.timeout,
                allow_redirects=False,
            )
        except requests.RequestException:
            # The payment decision already happened. Outcome delivery can be
            # retried later and must never change the original verdict.
            return

    def health(self) -> dict[str, Any]:
        """Return public connector status without exposing credentials."""
        if not self.enabled:
            return {
                "enabled": False,
                "healthy": False,
                "mode": "vulnerable_ctf",
                "fail_closed": False,
            }

        if not self.api_key:
            return {
                "enabled": True,
                "healthy": False,
                "mode": "fail_closed",
                "fail_closed": True,
            }

        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=self.timeout,
                allow_redirects=False,
            )
            body = response.json() if response.status_code == 200 else {}
            healthy = (
                response.status_code == 200
                and body.get("status") == "healthy"
            )
        except (requests.RequestException, ValueError):
            healthy = False

        return {
            "enabled": True,
            "healthy": healthy,
            "mode": "protected" if healthy else "fail_closed",
            "fail_closed": True,
        }
