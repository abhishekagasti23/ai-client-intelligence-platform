"""
Unit tests for PhoneValidator.
Coverage requirement: ≥ 90%.
"""
from __future__ import annotations

import pytest
from backend.app.modules.discovery.validators.phone import PhoneValidator


@pytest.fixture
def validator() -> PhoneValidator:
    return PhoneValidator()


@pytest.mark.parametrize("raw,expected", [
    # Valid Indian mobile numbers
    ("9876543210",       "+919876543210"),
    ("+91 9876543210",   "+919876543210"),
    ("98765 43210",      "+919876543210"),
    ("919876543210",     "+919876543210"),
    # Valid Indian landlines
    ("080-12345678",     "+918012345678"),
    ("044-23456789",     "+914423456789"),
    # Invalid: too short
    ("123456",           None),
    # Non-numeric
    ("call us",          None),
    # Empty
    ("",                 None),
    ("   ",              None),
])
def test_validate_one(validator: PhoneValidator, raw: str, expected: str | None) -> None:
    result = validator.validate_one(raw)
    assert result == expected


def test_validate_list_deduplicates(validator: PhoneValidator) -> None:
    raw = ["9876543210", "+91 9876543210", "9876543210"]
    result = validator.validate_list(raw)
    assert result == ["+919876543210"]


def test_validate_list_mobile_first(validator: PhoneValidator) -> None:
    """Mobile numbers should appear before landlines."""
    raw = ["011-23456789", "9876543210"]
    result = validator.validate_list(raw)
    assert result[0] == "+919876543210"   # mobile first
    assert result[1] == "+911123456789"   # landline second


def test_validate_list_empty(validator: PhoneValidator) -> None:
    assert validator.validate_list([]) == []
    assert validator.validate_list(["", "  "]) == []


def test_validate_list_all_invalid(validator: PhoneValidator) -> None:
    assert validator.validate_list(["abc", "123", "00000"]) == []


def test_validate_list_preserves_order_for_mobiles(validator: PhoneValidator) -> None:
    raw = ["9000000001", "8000000001", "7000000001"]
    result = validator.validate_list(raw)
    assert len(result) == 3
    # All mobile; order preserved
    assert result[0] == "+919000000001"


def test_classify_mobile(validator: PhoneValidator) -> None:
    assert validator._classify("+919876543210") == "mobile"


def test_validate_one_strips_spaces(validator: PhoneValidator) -> None:
    result = validator.validate_one("  9876543210  ")
    assert result == "+919876543210"
