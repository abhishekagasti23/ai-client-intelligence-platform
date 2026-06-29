# ADR-003: LLM Provider Abstraction via Protocol Interface

**Status:** Accepted
**Date:** 2025-01-01

## Context
The platform uses LLMs for audit generation, personalization, and scoring. Provider landscape changes rapidly; pricing and quality differ; we want to switch providers without changing business logic.

## Decision
Define `LLMProvider` abstract base class in `shared/ai/base.py`. All provider implementations (local, openai, anthropic, mock) implement this interface. Business logic receives `LLMProvider` via dependency injection — it never imports a concrete provider directly.

`CompletionRequest` and `CompletionResponse` are provider-neutral data classes.

## Consequences
- Switching providers: change `AI_PROVIDER` env var, no code changes.
- Testing: `MockAIProvider` gives deterministic tests without network calls.
- New provider: add one file in `shared/ai/providers/`, register in factory.
