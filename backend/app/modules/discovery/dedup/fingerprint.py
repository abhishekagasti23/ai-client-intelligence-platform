"""
Fingerprint-based deduplication engine.

Primary method: SHA-256 of normalised (name + city + phone).
Fallback: rapidfuzz Levenshtein similarity ≥ 90% for no-phone businesses.
The database UNIQUE constraint on fingerprint is the final backstop.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass

import structlog
from rapidfuzz import fuzz

log = structlog.get_logger(__name__)

SIMILARITY_THRESHOLD = 90  # percent; for Levenshtein fallback


@dataclass
class FingerprintResult:
    """Result of computing a business fingerprint."""
    fingerprint: str
    canonical_string: str
    is_duplicate: bool
    matched_business_id: str | None = None
    match_method: str = "none"  # "exact" | "fuzzy" | "none"


class FingerprintEngine:
    """
    Computes a stable SHA-256 fingerprint for business deduplication.

    Primary method: SHA-256 of normalised (name + city + phone).
    This is checked against businesses.fingerprint UNIQUE column.

    Fallback method: Levenshtein similarity ≥ 90% on name+city for
    businesses without a phone number. This prevents the same business
    appearing twice under slightly different name spellings.

    The database UNIQUE constraint on fingerprint is the final backstop.
    Even if the application layer misses a duplicate, the DB INSERT
    will raise IntegrityError which the repository catches and counts
    as a duplicate.
    """

    def compute(self, name: str, city: str, primary_phone: str = "") -> str:
        """
        Compute fingerprint from business attributes.
        Returns the SHA-256 hex digest (64 characters).
        """
        canonical = self._build_canonical(name, city, primary_phone)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _build_canonical(self, name: str, city: str, phone: str) -> str:
        """Build canonical string: normalised_name|city|phone."""
        norm_name = self._normalise_text(name)
        norm_city = city.lower().strip()
        norm_phone = phone.strip()  # Already E.164 from validator
        return f"{norm_name}|{norm_city}|{norm_phone}"

    def _normalise_text(self, text: str) -> str:
        """
        Normalise text for fingerprinting.
        Steps: NFKD unicode → ASCII fold → lowercase →
               remove punctuation → collapse whitespace.
        """
        # NFKD decomposition + ASCII fold (strips accents, diacritics)
        nfkd = unicodedata.normalize("NFKD", text)
        ascii_str = "".join(c for c in nfkd if not unicodedata.combining(c))
        # Lowercase
        lower = ascii_str.lower()
        # Remove punctuation (keep alphanumeric and spaces)
        clean = re.sub(r"[^a-z0-9\s]", "", lower)
        # Collapse whitespace
        return re.sub(r"\s+", " ", clean).strip()

    def is_similar_by_name(
        self,
        name_a: str,
        city_a: str,
        name_b: str,
        city_b: str,
    ) -> bool:
        """
        Fuzzy similarity fallback for businesses without phone numbers.
        Uses token_sort_ratio to handle word-order variations.
        Only compares within the same city.
        """
        if city_a.lower().strip() != city_b.lower().strip():
            return False
        score = fuzz.token_sort_ratio(
            self._normalise_text(name_a),
            self._normalise_text(name_b),
        )
        return score >= SIMILARITY_THRESHOLD
