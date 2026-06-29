"""
Unit tests for JWT token management and password hashing.

Tests:
- create_access_token / decode_access_token roundtrip
- create_refresh_token / decode_refresh_token roundtrip
- Expired token detection
- Wrong token type detection
- Malformed token detection
- Password hashing and verification
- needs_rehash detection
"""
from __future__ import annotations

import time
import uuid

import pytest

from shared.exceptions.base import AuthenticationError
from shared.security.jwt import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
)
from shared.security.passwords import hash_password, needs_rehash, verify_password

SECRET = "test-secret-key-for-unit-tests-minimum-32-chars-long"
ALGORITHM = "HS256"
USER_ID = str(uuid.uuid4())
TENANT_ID = str(uuid.uuid4())
ROLES = ["operator"]


@pytest.mark.unit
class TestAccessToken:
    """Tests for access token create/decode."""

    def test_access_token_roundtrip(self) -> None:
        token = create_access_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            roles=ROLES,
            secret_key=SECRET,
        )
        payload = decode_access_token(token, secret_key=SECRET)
        assert payload["sub"] == USER_ID
        assert payload["tenant"] == TENANT_ID
        assert payload["roles"] == ROLES
        assert payload["type"] == "access"

    def test_access_token_contains_jti(self) -> None:
        token = create_access_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            roles=ROLES,
            secret_key=SECRET,
        )
        payload = decode_access_token(token, secret_key=SECRET)
        assert "jti" in payload
        assert len(payload["jti"]) > 0

    def test_expired_access_token_raises_authentication_error(self) -> None:
        token = create_access_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            roles=ROLES,
            secret_key=SECRET,
            expire_minutes=-1,  # Already expired
        )
        with pytest.raises(AuthenticationError) as exc_info:
            decode_access_token(token, secret_key=SECRET)
        assert exc_info.value.error_code == "TOKEN_EXPIRED"

    def test_wrong_secret_raises_authentication_error(self) -> None:
        token = create_access_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            roles=ROLES,
            secret_key=SECRET,
        )
        with pytest.raises(AuthenticationError) as exc_info:
            decode_access_token(token, secret_key="wrong-secret-key-that-is-different-32ch")
        assert exc_info.value.error_code == "TOKEN_INVALID"

    def test_malformed_token_raises_authentication_error(self) -> None:
        with pytest.raises(AuthenticationError) as exc_info:
            decode_access_token("not.a.jwt.token", secret_key=SECRET)
        assert exc_info.value.error_code == "TOKEN_INVALID"

    def test_refresh_token_rejected_as_access_token(self) -> None:
        token, _ = create_refresh_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            secret_key=SECRET,
        )
        with pytest.raises(AuthenticationError) as exc_info:
            decode_access_token(token, secret_key=SECRET)
        assert exc_info.value.error_code == "TOKEN_WRONG_TYPE"

    def test_two_tokens_have_different_jti(self) -> None:
        t1 = create_access_token(USER_ID, TENANT_ID, ROLES, SECRET)
        t2 = create_access_token(USER_ID, TENANT_ID, ROLES, SECRET)
        p1 = decode_access_token(t1, secret_key=SECRET)
        p2 = decode_access_token(t2, secret_key=SECRET)
        assert p1["jti"] != p2["jti"]


@pytest.mark.unit
class TestRefreshToken:
    """Tests for refresh token create/decode."""

    def test_refresh_token_roundtrip(self) -> None:
        token, jti = create_refresh_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            secret_key=SECRET,
        )
        payload = decode_refresh_token(token, secret_key=SECRET)
        assert payload["sub"] == USER_ID
        assert payload["type"] == "refresh"
        assert payload["jti"] == jti

    def test_refresh_token_returns_jti(self) -> None:
        _, jti = create_refresh_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            secret_key=SECRET,
        )
        assert len(jti) == 36  # UUID format

    def test_expired_refresh_token_raises_authentication_error(self) -> None:
        token, _ = create_refresh_token(
            user_id=USER_ID,
            tenant_id=TENANT_ID,
            secret_key=SECRET,
            expire_days=-1,
        )
        with pytest.raises(AuthenticationError) as exc_info:
            decode_refresh_token(token, secret_key=SECRET)
        assert exc_info.value.error_code == "REFRESH_TOKEN_EXPIRED"

    def test_access_token_rejected_as_refresh_token(self) -> None:
        token = create_access_token(USER_ID, TENANT_ID, ROLES, SECRET)
        with pytest.raises(AuthenticationError) as exc_info:
            decode_refresh_token(token, secret_key=SECRET)
        assert exc_info.value.error_code == "TOKEN_WRONG_TYPE"


@pytest.mark.unit
class TestPasswordHashing:
    """Tests for bcrypt password hashing."""

    def test_hash_password_returns_non_empty_string(self) -> None:
        hashed = hash_password("my-secure-password-123")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_hash_is_not_plain_text(self) -> None:
        plain = "my-secure-password-123"
        hashed = hash_password(plain)
        assert hashed != plain

    def test_verify_correct_password(self) -> None:
        plain = "correct-horse-battery-staple"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_wrong_password(self) -> None:
        hashed = hash_password("correct-password")
        assert verify_password("wrong-password", hashed) is False

    def test_verify_empty_password_against_hash(self) -> None:
        hashed = hash_password("some-password")
        assert verify_password("", hashed) is False

    def test_two_hashes_of_same_password_differ(self) -> None:
        plain = "same-password"
        h1 = hash_password(plain)
        h2 = hash_password(plain)
        assert h1 != h2  # bcrypt uses random salt

    def test_both_hashes_verify_correctly(self) -> None:
        plain = "same-password"
        h1 = hash_password(plain)
        h2 = hash_password(plain)
        assert verify_password(plain, h1) is True
        assert verify_password(plain, h2) is True

    def test_verify_malformed_hash_returns_false(self) -> None:
        assert verify_password("password", "not-a-bcrypt-hash") is False

    def test_needs_rehash_returns_bool(self) -> None:
        hashed = hash_password("test-password")
        result = needs_rehash(hashed)
        assert isinstance(result, bool)
