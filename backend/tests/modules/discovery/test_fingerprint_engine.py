"""
Unit tests for FingerprintEngine.
Coverage requirement: ≥ 90%.
"""
from __future__ import annotations

import pytest
from backend.app.modules.discovery.dedup.fingerprint import FingerprintEngine


@pytest.fixture
def engine() -> FingerprintEngine:
    return FingerprintEngine()


def test_same_inputs_produce_same_fingerprint(engine: FingerprintEngine) -> None:
    fp1 = engine.compute("Dr Sharma Dental", "Bengaluru", "+919876543210")
    fp2 = engine.compute("Dr Sharma Dental", "Bengaluru", "+919876543210")
    assert fp1 == fp2


def test_punctuation_normalised(engine: FingerprintEngine) -> None:
    fp1 = engine.compute("Dr. Sharma Dental Clinic", "Bengaluru", "+91987")
    fp2 = engine.compute("Dr Sharma Dental Clinic",  "Bengaluru", "+91987")
    assert fp1 == fp2


def test_case_normalised(engine: FingerprintEngine) -> None:
    fp1 = engine.compute("SHARMA DENTAL", "bengaluru", "+91987")
    fp2 = engine.compute("sharma dental", "BENGALURU", "+91987")
    assert fp1 == fp2


def test_different_phone_different_fingerprint(engine: FingerprintEngine) -> None:
    fp1 = engine.compute("Same Business", "Mumbai", "+919000000001")
    fp2 = engine.compute("Same Business", "Mumbai", "+919000000002")
    assert fp1 != fp2


def test_different_city_different_fingerprint(engine: FingerprintEngine) -> None:
    fp1 = engine.compute("Same Business", "Mumbai", "")
    fp2 = engine.compute("Same Business", "Delhi",  "")
    assert fp1 != fp2


def test_fingerprint_is_sha256_hex(engine: FingerprintEngine) -> None:
    fp = engine.compute("Test", "City", "")
    assert len(fp) == 64
    assert all(c in "0123456789abcdef" for c in fp)


def test_fingerprint_without_phone(engine: FingerprintEngine) -> None:
    fp = engine.compute("Business", "City")
    assert len(fp) == 64


def test_fuzzy_similar_names(engine: FingerprintEngine) -> None:
    assert engine.is_similar_by_name(
        "Dr. Sharma Dental Clinic", "Bengaluru",
        "Dr Sharma Dental Clinic", "Bengaluru",
    ) is True


def test_fuzzy_different_city_not_similar(engine: FingerprintEngine) -> None:
    assert engine.is_similar_by_name(
        "Sharma Dental", "Bengaluru",
        "Sharma Dental", "Mumbai",
    ) is False


def test_fuzzy_very_different_names_not_similar(engine: FingerprintEngine) -> None:
    assert engine.is_similar_by_name(
        "Sharma Dental",  "Bengaluru",
        "Kumar Eye Clinic", "Bengaluru",
    ) is False


def test_normalise_text_removes_diacritics(engine: FingerprintEngine) -> None:
    normalised = engine._normalise_text("Café Résumé")
    assert "é" not in normalised
    assert "cafe" in normalised


def test_normalise_text_collapses_whitespace(engine: FingerprintEngine) -> None:
    normalised = engine._normalise_text("  Dr.   Sharma   ")
    assert "  " not in normalised


def test_unicode_normalisation(engine: FingerprintEngine) -> None:
    # Hindi business name — NFKD should not crash
    fp = engine.compute("डेंटल क्लिनिक", "Bengaluru", "")
    assert len(fp) == 64
