"""
Phone number validator for Indian numbers.

Uses libphonenumber (phonenumbers package) for parsing, validation,
and E.164 normalisation. Enforces Indian number conventions.
PII rules: never log full phone numbers.
"""
from __future__ import annotations

import re

import phonenumbers
from phonenumbers import PhoneNumberFormat, PhoneNumberType
import structlog

log = structlog.get_logger(__name__)

INDIAN_MOBILE_PATTERN = re.compile(r"\+91[6-9]\d{9}$")


class PhoneValidator:
    """
    Validates and normalises phone numbers to E.164 format.
    Uses libphonenumber for parsing; enforces Indian number conventions.
    Returns only valid, unique, normalised numbers.
    Mobile numbers are ordered before landlines in output.
    """

    def validate_list(self, raw_phones: list[str]) -> list[str]:
        """
        Takes a list of raw phone strings; returns deduplicated E.164 list.
        Preserves order; places mobile numbers before landlines.
        """
        validated: dict[str, str] = {}  # e164 → type
        for raw in raw_phones:
            result = self.validate_one(raw)
            if result and result not in validated:
                validated[result] = self._classify(result)

        # Mobile first, landline second
        return (
            [k for k, v in validated.items() if v == "mobile"]
            + [k for k, v in validated.items() if v != "mobile"]
        )

    def validate_one(self, raw: str) -> str | None:
        """
        Parse and validate a single phone number.
        Returns E.164 string or None if invalid.
        PII: logs only first 4 chars on error, never the full number.
        """
        if not raw:
            return None

        # Strip non-numeric characters except leading +
        cleaned = re.sub(r"[^\d+]", "", raw.strip())
        if not cleaned:
            return None

        try:
            parsed = phonenumbers.parse(cleaned, "IN")
            if not phonenumbers.is_valid_number(parsed):
                log.debug("phone_invalid", raw_prefix=raw[:4] if raw else "")
                return None
            e164 = phonenumbers.format_number(parsed, PhoneNumberFormat.E164)
            return e164
        except phonenumbers.NumberParseException:
            log.debug("phone_parse_error", raw_prefix=raw[:4] if raw else "")
            return None

    def _classify(self, e164: str) -> str:
        """Classify an E.164 number as mobile or landline."""
        try:
            parsed = phonenumbers.parse(e164, None)
            ptype = phonenumbers.number_type(parsed)
            if ptype in (PhoneNumberType.MOBILE, PhoneNumberType.FIXED_LINE_OR_MOBILE):
                return "mobile"
            return "landline"
        except Exception:
            return "unknown"
