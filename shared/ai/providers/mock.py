"""
Mock AI provider for tests — deterministic, no external dependencies.

Returns predictable responses for all prompt types.
Useful for unit and integration tests that don't need real LLM output.

The mock provider is selected when AI_PROVIDER=mock (set in test environment).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from shared.ai.base import (
    CompletionRequest,
    CompletionResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    LLMProvider,
)

# Embedding dimension — matches typical sentence-transformer output
MOCK_EMBEDDING_DIMENSIONS = 384


class MockAIProvider(LLMProvider):
    """
    Deterministic mock LLM provider for testing.

    Behaviour:
    - complete(): Returns a JSON string based on the prompt content
    - embed(): Returns a deterministic embedding vector derived from the text hash
    - health_check(): Always returns True
    - No network calls, no model loading, instant responses
    """

    def __init__(
        self,
        response_template: str | None = None,
        should_fail: bool = False,
        fail_message: str = "Mock provider forced failure",
    ) -> None:
        self._response_template = response_template
        self._should_fail = should_fail
        self._fail_message = fail_message
        self._call_count = 0

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return "mock-model-v1"

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Return a deterministic completion based on the prompt."""
        self._call_count += 1

        if self._should_fail:
            from shared.exceptions.base import AIProviderError
            raise AIProviderError(
                message=self._fail_message,
                provider="mock",
                error_code="MOCK_PROVIDER_FORCED_FAILURE",
            )

        if self._response_template:
            text = self._response_template
        else:
            # Generate a plausible-looking JSON response for audit/scoring prompts
            text = self._generate_mock_response(request.prompt)

        return CompletionResponse(
            text=text,
            model=self.model_name,
            provider=self.provider_name,
            prompt_tokens=len(request.prompt.split()),
            completion_tokens=len(text.split()),
            total_tokens=len(request.prompt.split()) + len(text.split()),
            finish_reason="stop",
            metadata={"call_count": self._call_count},
        )

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """Return a deterministic embedding vector derived from text hash."""
        # Derive a consistent vector from the text's SHA-256 hash
        text_hash = hashlib.sha256(request.text.encode()).digest()

        # Expand to MOCK_EMBEDDING_DIMENSIONS floats in range [-1, 1]
        embedding: list[float] = []
        for i in range(MOCK_EMBEDDING_DIMENSIONS):
            byte_index = i % len(text_hash)
            value = (text_hash[byte_index] / 127.5) - 1.0
            embedding.append(round(value, 6))

        return EmbeddingResponse(
            embedding=embedding,
            model=self.model_name,
            provider=self.provider_name,
            dimensions=MOCK_EMBEDDING_DIMENSIONS,
        )

    async def health_check(self) -> bool:
        """Mock provider is always healthy."""
        return not self._should_fail

    @property
    def call_count(self) -> int:
        """Number of complete() calls made — useful for test assertions."""
        return self._call_count

    def reset(self) -> None:
        """Reset call count — use between test cases."""
        self._call_count = 0

    def _generate_mock_response(self, prompt: str) -> str:
        """Generate a context-aware mock response based on prompt keywords."""
        prompt_lower = prompt.lower()

        # Audit report response
        if "audit" in prompt_lower or "website score" in prompt_lower:
            return json.dumps({
                "website_score": 45,
                "seo_score": 38,
                "digital_presence_score": 52,
                "automation_readiness": "low",
                "lost_revenue_estimate_inr": 150000,
                "recommendations": [
                    "Build a mobile-friendly website",
                    "Set up Google Business Profile",
                    "Start basic SEO with local keywords",
                ],
                "growth_opportunities": [
                    "WhatsApp Business automation",
                    "Online booking system",
                ],
                "summary": (
                    "This business has significant digital growth potential. "
                    "A basic web presence and automation could double leads within 6 months."
                ),
            })

        # Lead scoring response
        if "score" in prompt_lower or "lead" in prompt_lower:
            return json.dumps({
                "revenue_potential_score": 72,
                "automation_opportunity_score": 68,
                "digital_maturity_score": 35,
                "priority_score": 65,
                "reasoning": "Business shows strong revenue indicators but low digital maturity.",
            })

        # Competitor analysis response
        if "competitor" in prompt_lower:
            return json.dumps({
                "competitors": [
                    {"name": "Competitor A", "website": "competitor-a.com", "strengths": ["SEO"]},
                    {"name": "Competitor B", "website": "competitor-b.com", "strengths": ["Reviews"]},
                ],
                "competitive_gaps": ["No online booking", "Weak social media"],
            })

        # Generic fallback
        return json.dumps({
            "status": "ok",
            "message": "Mock AI response",
            "prompt_length": len(prompt),
        })
