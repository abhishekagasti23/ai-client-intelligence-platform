"""
Email validator — two-stage: syntax check + MX record lookup.

Uses dnspython for MX record verification.
MX check runs in a thread (asyncio.to_thread) to avoid blocking the event loop.
Domain results are cached to avoid redundant DNS lookups within a job.
PII rules: never log full email addresses; log only the domain.
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass

import dns.resolver
import dns.exception
import structlog

log = structlog.get_logger(__name__)

# RFC 5322-compliant email regex (simplified for practical use)
EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)
MAX_EMAIL_LENGTH = 254


@dataclass
class EmailValidationResult:
    """Result of validating a single email address."""
    email: str
    is_valid: bool
    has_mx: bool
    reason: str = ""


class EmailValidator:
    """
    Two-stage email validation: syntax check + MX record lookup.

    MX check is performed via asyncio.to_thread to avoid blocking.
    Results are cached per-domain within a validator instance lifetime.
    On MX lookup timeout, the email is accepted (optimistic; avoids
    rejecting valid addresses due to transient DNS failures).
    """

    def __init__(self) -> None:
        self._mx_cache: dict[str, bool] = {}  # domain → has_mx

    async def validate_list(self, raw_emails: list[str]) -> list[str]:
        """
        Returns validated, deduplicated, normalised email list.
        Preserves order. MX checks use cached results.
        """
        seen: set[str] = set()
        valid: list[str] = []
        for raw in raw_emails:
            result = await self.validate_one(raw)
            if result.is_valid and result.email not in seen:
                seen.add(result.email)
                valid.append(result.email)
        return valid

    async def validate_one(self, raw: str) -> EmailValidationResult:
        """Validate a single email address. Returns EmailValidationResult."""
        if not raw:
            return EmailValidationResult("", False, False, "empty")

        normalised = raw.strip().lower()

        if len(normalised) > MAX_EMAIL_LENGTH:
            return EmailValidationResult(normalised, False, False, "too_long")

        if not EMAIL_REGEX.match(normalised):
            return EmailValidationResult(normalised, False, False, "syntax_fail")

        domain = normalised.split("@")[1]
        has_mx = await self._check_mx(domain)

        return EmailValidationResult(
            email=normalised,
            is_valid=has_mx,  # Require MX record for full validity
            has_mx=has_mx,
            reason="" if has_mx else "no_mx_records",
        )

    async def _check_mx(self, domain: str) -> bool:
        """Check if domain has MX records. Results cached per instance."""
        if domain in self._mx_cache:
            return self._mx_cache[domain]
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(self._resolve_mx, domain),
                timeout=5.0,
            )
            self._mx_cache[domain] = result
            return result
        except asyncio.TimeoutError:
            log.debug("email_mx_timeout", domain=domain)
            self._mx_cache[domain] = True  # Optimistic: accept on timeout
            return True
        except Exception:
            self._mx_cache[domain] = False
            return False

    def _resolve_mx(self, domain: str) -> bool:
        """Synchronous MX record resolver. Run via asyncio.to_thread."""
        try:
            dns.resolver.resolve(domain, "MX")
            return True
        except (dns.exception.DNSException, Exception):
            return False
