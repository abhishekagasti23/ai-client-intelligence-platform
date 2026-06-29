"""Unit tests for PlatformSettings configuration."""
from __future__ import annotations

import pytest

from shared.config.base import AppEnvironment, AIProvider, PlatformSettings, get_platform_settings


@pytest.mark.unit
class TestPlatformSettingsDefaults:
    def test_app_env_is_enum(self) -> None:
        s = PlatformSettings()
        assert isinstance(s.app_env, AppEnvironment)

    def test_default_debug_is_false(self) -> None:
        s = PlatformSettings()
        assert s.debug is False

    def test_default_jwt_algorithm_is_hs256(self) -> None:
        s = PlatformSettings()
        assert s.jwt_algorithm == "HS256"

    def test_pool_size_in_valid_range(self) -> None:
        s = PlatformSettings()
        assert 1 <= s.database_pool_size <= 50

    def test_ai_provider_configurable(self) -> None:
        s = PlatformSettings(ai_provider=AIProvider.MOCK)
        assert s.ai_provider == AIProvider.MOCK


@pytest.mark.unit
class TestPlatformSettingsValidators:
    def test_allowed_hosts_accepts_list_directly(self) -> None:
        s = PlatformSettings(allowed_hosts=["a.com", "b.com"])
        assert "a.com" in s.allowed_hosts
        assert "b.com" in s.allowed_hosts

    def test_allowed_hosts_parses_comma_string(self) -> None:
        s = PlatformSettings(allowed_hosts="localhost,127.0.0.1,myapp.com")
        assert "localhost" in s.allowed_hosts
        assert "myapp.com" in s.allowed_hosts

    def test_cors_origins_accepts_list(self) -> None:
        s = PlatformSettings(cors_origins=["http://localhost:3000"])
        assert "http://localhost:3000" in s.cors_origins

    def test_cors_origins_parses_comma_string(self) -> None:
        s = PlatformSettings(cors_origins="http://a.com,http://b.com")
        assert "http://a.com" in s.cors_origins
        assert "http://b.com" in s.cors_origins


@pytest.mark.unit
class TestPlatformSettingsProperties:
    def test_is_development(self) -> None:
        s = PlatformSettings(app_env=AppEnvironment.DEVELOPMENT)
        assert s.is_development is True
        assert s.is_production is False

    def test_is_test(self) -> None:
        s = PlatformSettings(app_env=AppEnvironment.TEST)
        assert s.is_test is True

    def test_is_production(self) -> None:
        s = PlatformSettings(app_env=AppEnvironment.PRODUCTION)
        assert s.is_production is True
        assert s.is_development is False


@pytest.mark.unit
class TestGetPlatformSettings:
    def test_returns_settings_instance(self, settings) -> None:
        assert isinstance(settings, PlatformSettings)

    def test_settings_is_cached(self) -> None:
        get_platform_settings.cache_clear()
        s1 = get_platform_settings()
        s2 = get_platform_settings()
        assert s1 is s2
        get_platform_settings.cache_clear()
