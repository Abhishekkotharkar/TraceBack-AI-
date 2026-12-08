# TraceBack AI

Cross-platform lost-phone recovery and device ownership protection, designed around visible consent and honest platform limits.

**State:** Phase 12 Smart Security and Emergency Rescue is in progress. Android/backend work has build and focused-test evidence; database-backed integration and iOS platform verification remain pending. No production deployment or external publication is authorized.

Start with [project scope](PRODUCT.md), the [requirements register](REQUIREMENTS.md), [architecture](ARCHITECTURE.md), and [current Phase 12 status](docs/management/PHASE_12.md). Browse the [documentation index](docs/INDEX.md); initial setup evidence is recorded in [Phase 00](docs/management/PHASE_00_REPORT.md).

## Repository layout

| Path | Intended responsibility |
| --- | --- |
| apps/android/ | Kotlin and Jetpack Compose client |
| apps/ios/ | Swift and SwiftUI client |
| apps/web/ | Next.js user recovery website |
| apps/admin/ | Next.js restricted operations dashboard |
| apps/retailer/ | Next.js consent-based verification portal |
| backend/ | FastAPI domains, API, workers |
| database/ | PostgreSQL/PostGIS schema and migrations |
| packages/ | Shared contracts, design tokens, generated clients |
| recovery-engines/ | Online, BLE, radar, and assistance boundaries |
| security/ | Security review artifacts and policy fixtures |
| infrastructure/ | Docker and Nginx deployment definitions |
| scripts/ | Repository maintenance and verification |
| tests/ | Future cross-component acceptance tests |
| docs/ | Product, architecture, delivery, and review baseline |
| confidential/ | Local invention working papers, excluded from Git |

Directories contain responsibility READMEs, not implementation stubs. Run `python scripts/verify_docs.py` from this root to check the documentation set.

A cloud Device ID identifies a registry record; it is not a hardware beacon or proof of title. A reset may destroy app credentials and finding capability. See [platform feasibility](docs/architecture/PLATFORM_FEASIBILITY.md) before making product claims.
