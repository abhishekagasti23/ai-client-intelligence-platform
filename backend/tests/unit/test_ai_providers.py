"""
Unit tests for the MockAIProvider.

Tests:
- complete() returns CompletionResponse with correct fields
- embed() returns deterministic EmbeddingResponse
- health_check() returns True normally, False when should_fail=True
- call_count tracks invocations
- reset() clears call count
- should_fail raises AIProviderError
- Context-aware responses (audit, scoring, competitor keywords)
"""
from __future__ import annotations

import pytest
import pytest_asyncio

from shared.ai.base import CompletionRequest, EmbeddingRequest
from shared.ai.providers.mock import MockAIProvider
from shared.exceptions.base import AIProviderError


@pytest.mark.unit
class TestMockAIProviderComplete:
    """Tests for MockAIProvider.complete()"""

    @pytest.mark.asyncio
    async def test_complete_returns_completion_response(self) -> None:
        provider = MockAIProvider()
        req = CompletionRequest(prompt="Analyze this business website")
        resp = await provider.complete(req)
        assert resp.text
        assert resp.model == "mock-model-v1"
        assert resp.provider == "mock"

    @pytest.mark.asyncio
    async def test_complete_tracks_call_count(self) -> None:
        provider = MockAIProvider()
        assert provider.call_count == 0
        await provider.complete(CompletionRequest(prompt="test"))
        await provider.complete(CompletionRequest(prompt="test"))
        assert provider.call_count == 2

    @pytest.mark.asyncio
    async def test_complete_uses_response_template_when_set(self) -> None:
        provider = MockAIProvider(response_template="custom response")
        resp = await provider.complete(CompletionRequest(prompt="test"))
        assert resp.text == "custom response"

    @pytest.mark.asyncio
    async def test_complete_raises_when_should_fail(self) -> None:
        provider = MockAIProvider(should_fail=True, fail_message="Forced failure")
        with pytest.raises(AIProviderError) as exc_info:
            await provider.complete(CompletionRequest(prompt="test"))
        assert "Forced failure" in exc_info.value.message

    @pytest.mark.asyncio
    async def test_complete_returns_audit_response_for_audit_prompt(self) -> None:
        import json
        provider = MockAIProvider()
        resp = await provider.complete(CompletionRequest(prompt="generate website audit score"))
        data = json.loads(resp.text)
        assert "website_score" in data
        assert "seo_score" in data
        assert "recommendations" in data

    @pytest.mark.asyncio
    async def test_complete_returns_scoring_response_for_lead_prompt(self) -> None:
        import json
        provider = MockAIProvider()
        resp = await provider.complete(CompletionRequest(prompt="calculate lead score"))
        data = json.loads(resp.text)
        assert "priority_score" in data

    @pytest.mark.asyncio
    async def test_complete_reports_token_counts(self) -> None:
        provider = MockAIProvider()
        resp = await provider.complete(CompletionRequest(prompt="Hello world"))
        assert resp.prompt_tokens > 0
        assert resp.completion_tokens > 0
        assert resp.total_tokens == resp.prompt_tokens + resp.completion_tokens


@pytest.mark.unit
class TestMockAIProviderEmbed:
    """Tests for MockAIProvider.embed()"""

    @pytest.mark.asyncio
    async def test_embed_returns_embedding_response(self) -> None:
        provider = MockAIProvider()
        resp = await provider.embed(EmbeddingRequest(text="some business"))
        assert isinstance(resp.embedding, list)
        assert len(resp.embedding) == 384

    @pytest.mark.asyncio
    async def test_embed_is_deterministic(self) -> None:
        """Same text always produces the same embedding."""
        provider = MockAIProvider()
        req = EmbeddingRequest(text="reproducible test text")
        r1 = await provider.embed(req)
        r2 = await provider.embed(req)
        assert r1.embedding == r2.embedding

    @pytest.mark.asyncio
    async def test_different_texts_produce_different_embeddings(self) -> None:
        provider = MockAIProvider()
        r1 = await provider.embed(EmbeddingRequest(text="business A"))
        r2 = await provider.embed(EmbeddingRequest(text="business B"))
        assert r1.embedding != r2.embedding

    @pytest.mark.asyncio
    async def test_embed_values_in_range(self) -> None:
        provider = MockAIProvider()
        resp = await provider.embed(EmbeddingRequest(text="test"))
        for val in resp.embedding:
            assert -1.0 <= val <= 1.0, f"Embedding value {val} out of range [-1, 1]"


@pytest.mark.unit
class TestMockAIProviderHealthAndReset:
    """Tests for health_check() and reset()"""

    @pytest.mark.asyncio
    async def test_health_check_returns_true_by_default(self) -> None:
        provider = MockAIProvider()
        assert await provider.health_check() is True

    @pytest.mark.asyncio
    async def test_health_check_returns_false_when_should_fail(self) -> None:
        provider = MockAIProvider(should_fail=True)
        assert await provider.health_check() is False

    def test_reset_clears_call_count(self) -> None:
        provider = MockAIProvider()
        provider._call_count = 5
        provider.reset()
        assert provider.call_count == 0

    def test_provider_name_is_mock(self) -> None:
        provider = MockAIProvider()
        assert provider.provider_name == "mock"

    def test_model_name_is_set(self) -> None:
        provider = MockAIProvider()
        assert len(provider.model_name) > 0
