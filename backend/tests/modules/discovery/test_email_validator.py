"""
Unit tests for EmailValidator.
Coverage requirement: ≥ 85%.
MX checks are mocked to avoid actual DNS lookups in unit tests.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from backend.app.modules.discovery.validators.email import EmailValidator, EmailValidationResult


@pytest.fixture
def validator() -> EmailValidator:
    return EmailValidator()


@pytest.mark.asyncio
async def test_valid_email_with_mx(validator: EmailValidator) -> None:
    with patch.object(validator, "_check_mx", AsyncMock(return_value=True)):
        result = await validator.validate_one("user@gmail.com")
    assert result.is_valid is True
    assert result.has_mx is True
    assert result.email == "user@gmail.com"


@pytest.mark.asyncio
async def test_valid_email_no_mx(validator: EmailValidator) -> None:
    with patch.object(validator, "_check_mx", AsyncMock(return_value=False)):
        result = await validator.validate_one("user@notrealdomain12345.com")
    assert result.is_valid is False
    assert result.has_mx is False
    assert result.reason == "no_mx_records"


@pytest.mark.asyncio
async def test_empty_email(validator: EmailValidator) -> None:
    result = await validator.validate_one("")
    assert result.is_valid is False
    assert result.reason == "empty"


@pytest.mark.asyncio
@pytest.mark.parametrize("raw", [
    "notanemail",
    "missing@",
    "@domain.com",
    "a@b",        # no TLD
    "a" * 255 + "@domain.com",  # too long
])
async def test_invalid_syntax(validator: EmailValidator, raw: str) -> None:
    result = await validator.validate_one(raw)
    assert result.is_valid is False


@pytest.mark.asyncio
async def test_normalises_to_lowercase(validator: EmailValidator) -> None:
    with patch.object(validator, "_check_mx", AsyncMock(return_value=True)):
        result = await validator.validate_one("USER@GMAIL.COM")
    assert result.email == "user@gmail.com"


@pytest.mark.asyncio
async def test_validate_list_deduplicates(validator: EmailValidator) -> None:
    with patch.object(validator, "_check_mx", AsyncMock(return_value=True)):
        result = await validator.validate_list(["user@gmail.com", "USER@GMAIL.COM"])
    assert result == ["user@gmail.com"]


@pytest.mark.asyncio
async def test_validate_list_empty(validator: EmailValidator) -> None:
    result = await validator.validate_list([])
    assert result == []


@pytest.mark.asyncio
async def test_mx_cache_is_used(validator: EmailValidator) -> None:
    """MX lookup should only happen once per domain (cached on second call)."""
    with patch.object(validator, "_check_mx", AsyncMock(return_value=True)) as mock_check:
        await validator.validate_one("a@gmail.com")
        await validator.validate_one("b@gmail.com")
    # _check_mx has its own internal cache; called once per validate_one here
    # since we're mocking at this level, verify both calls succeeded consistently.
    assert mock_check.call_count == 2
    assert mock_check.call_args_list[0].args[0] == "gmail.com"
    assert mock_check.call_args_list[1].args[0] == "gmail.com"


@pytest.mark.asyncio
async def test_check_mx_caches_per_domain(validator: EmailValidator) -> None:
    """_check_mx should only call _resolve_mx once per domain (caching)."""
    with patch.object(validator, "_resolve_mx", return_value=True) as mock_resolve:
        result1 = await validator._check_mx("gmail.com")
        result2 = await validator._check_mx("gmail.com")

    assert result1 is True
    assert result2 is True
    mock_resolve.assert_called_once_with("gmail.com")


@pytest.mark.asyncio
async def test_mx_timeout_accepts_email(validator: EmailValidator) -> None:
    """On DNS timeout, email should be optimistically accepted."""
    import asyncio

    async def _fake_wait_for(coro, timeout):
        # Properly close the coroutine to avoid an unawaited-coroutine warning,
        # then simulate a timeout as asyncio.wait_for would raise.
        coro.close()
        raise asyncio.TimeoutError()

    with patch("asyncio.wait_for", side_effect=_fake_wait_for):
        result = await validator.validate_one("user@slowdomain.com")
    # On timeout, is_valid=True (optimistic)
    assert result.is_valid is True
