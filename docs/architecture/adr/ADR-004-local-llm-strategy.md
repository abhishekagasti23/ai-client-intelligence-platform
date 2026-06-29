# ADR-004: GPT4All as Primary Local LLM (GGUF), LM Studio as Fallback

**Status:** Accepted
**Date:** 2025-01-01

## Context
SPEP §5 mandates local-first AI to keep Stage 1 costs near zero. Multiple local inference options exist: Ollama, GPT4All, LM Studio, llama.cpp.

## Decision
- **Primary:** GPT4All Python library with GGUF model files (models/ directory).
  - Reason: Pure Python, pip-installable, no daemon required, loads model in-process.
- **Fallback:** LM Studio HTTP endpoint (OpenAI-compatible).
  - Reason: GUI-friendly for non-technical setup; covers Mac/Windows users who cannot easily run GPT4All.
- **Deprecated:** Ollama (replaced in SPEP v1.1 due to daemon requirement complexity).

Model: `mistral-7b-instruct-v0.1.Q4_0.gguf` — 4GB, runs on 8GB RAM, strong instruction following.

## Consequences
- models/ directory is gitignored (files are large).
- `LocalAIProvider` auto-detects which backend to use at startup.
- Zero cost for AI inference in development and Stage 1 production.
