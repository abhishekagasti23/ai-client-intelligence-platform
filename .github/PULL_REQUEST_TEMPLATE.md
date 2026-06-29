## Summary
<!-- What does this PR implement or fix? -->

## Milestone
<!-- Which milestone does this belong to? (e.g., M1 Foundation, M2 Platform Core) -->
Milestone: M

## IGF Compliance Checklist

- [ ] All new code has type hints (mypy passes)
- [ ] Logging added to new services and functions
- [ ] Error handling in place (no bare except blocks)
- [ ] Unit tests written for new business logic
- [ ] Integration tests written if new API endpoints added
- [ ] No hardcoded magic strings or numbers
- [ ] All new environment variables documented in `.env.example`
- [ ] No breaking changes to shared library interfaces (or ADR filed)
- [ ] Module ownership respected (no cross-module internal imports)
- [ ] Documentation updated (docstrings, relevant `.md` files)

## RIB Compliance Checklist

- [ ] Files created in the correct RIB-defined locations
- [ ] No new top-level folders without ADR
- [ ] Database migrations follow the defined migration sequence
- [ ] Events use canonical names from the event registry
- [ ] API endpoints follow `/api/v1/` convention

## Testing

- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] `make test-unit` passes
- [ ] `make test-integration` passes (if applicable)

## Architecture Changes

- [ ] No architecture changes in this PR (if yes, ADR filed)
- ADR filed: <!-- link if applicable -->

## Notes for Reviewer
<!-- Any context, decisions, or trade-offs to call out -->
