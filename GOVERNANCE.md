# Governance

This repository is governed by two authoritative documents:

## 1. Implementation Governance Framework (IGF)

**Location:** [docs/governance/IGF_v1.0.md](docs/governance/IGF_v1.0.md)

The IGF is the **engineering constitution** of this repository. It defines:
- Engineering principles (Clean Architecture, SOLID, KISS, YAGNI)
- Repository structure governance
- Module ownership rules
- Database, API, and event governance
- Security, testing, and logging standards
- Code review and merge policy
- Definition of Done

Every implementation, PR, module, migration, and architectural decision must comply with the IGF.

## 2. Repository Integration Blueprint (RIB)

**Location:** [docs/governance/RIB_v1.0.md](docs/governance/RIB_v1.0.md)

The RIB is the **master architectural map** that answers:
- Exactly which folder owns which component
- Exactly which milestone creates which files, tables, events, and APIs
- Exactly how packages import each other
- Exactly how every service communicates at runtime

## Deviations

Any deviation from the IGF or RIB requires a formal Architecture Decision Record (ADR) in [docs/architecture/adr/](docs/architecture/adr/).

## Document Priority

1. IGF (engineering constitution)
2. RIB (architectural map)
3. EDS (technical contract)
4. SPEP (execution constraints)
5. PEEF (milestone framework)
6. Milestone Specifications (M1–M13)
