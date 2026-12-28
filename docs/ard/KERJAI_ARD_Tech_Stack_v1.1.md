# KERJAI — Architecture & Technology Stack Decision Record
## ARD / Tech Stack Specification v1.1

| Field | Value |
|---|---|
| Document ID | KERJAI-ARD-001 |
| Date | 27 December 2026 |
| Status | Reviewed baseline v1.1; approve before implementation |
| Review | KERJAI_ARD_Review_v1.0.md (verdict: SESUAI, revisi minor diterapkan) |
| Product | KERJAI AI-Adaptive Smart ERP & Hybrid Smart Office |
| Parent docs | Blueprint SSoT v2.2; PRD & User Stories v2.0; Sitemap & User Flow v1.0 |
| Hierarchy note | ARD ini merupakan layer 3 hierarki dokumen ("SAD/ADR" pada Blueprint §0.2): dokumen arsitektur + log ADR. Rename file opsional, keputusan product owner |
| Architecture | Modular monolith + background workers |
| Initial focus | SME distribution & trading |
| Deployment | Client server/VM or KERJAI Smart Office Box |

> This document is a proposed architecture baseline, not a claim that the system is already implemented. Pin exact patch versions and container digests at release time. Never deploy floating `latest`, nightly, canary, or unreviewed dependencies to production. Version facts in this document were verified against official sources on 27 December 2026 (see §20) and must be re-verified at each release.

---

# 1. Executive Decision

Build KERJAI as a **modular monolith** with explicit boundaries for ERP transactions, reporting, AI, adaptive configuration, and platform operations. This is the best balance for a small team: one product and deployment, but clear domain separation so components can be extracted later if real scale requires it.

## 1.1 Recommended stack

| Layer | Recommendation | Why |
|---|---|---|
| Web | Next.js 16 Active LTS (pin exact minor, ≥16.3), React, TypeScript | Supported production framework; re-check support phase when Next.js 17 ships |
| UI | Tailwind CSS + shadcn/ui (Radix primitives) | Consistent, accessible component system |
| Forms | React Hook Form + Zod | Strong client validation; server validates again |
| Server state | TanStack Query | Cache, mutations and invalidation |
| Tables | TanStack Table where needed | Complex ERP grids |
| Backend | Python 3.14 (pin exact minor) + FastAPI + Pydantic v2 | Typed API and strong AI/document ecosystem; 3.13.x fallback only if a critical dependency is incompatible (decision recorded in ADR) |
| ORM | SQLAlchemy 2.x | Mature relational data access |
| Migrations | Alembic | Versioned database changes |
| Database | PostgreSQL 18, pinned supported minor | Mature, relational integrity, JSONB; supported until ~Nov 2030 |
| Vector search | pgvector extension | Initial RAG without another database |
| Jobs | PostgreSQL-backed job table first; RQ + **Valkey 8.x (BSD-3)** or Redis 7.2.x (BSD) when async workload requires it | License-safe for commercial appliance bundling; Redis 7.4+ and Redis 8 are RSAL/SSPL/AGPL — requires explicit ADR decision (ADR-013) |
| File storage | Persistent local volume behind storage adapter | Simple appliance; S3-compatible later |
| Local AI | Ollama behind internal AI Gateway | Simple first local model runtime |
| OCR | Benchmark PaddleOCR vs Tesseract | Select based on Indonesian invoice/nota tests |
| Proxy/TLS | Caddy | Simple single-server HTTPS |
| Packaging | Docker Engine + Docker Compose | Reproducible client deployment |
| Tests | Pytest, Vitest, React Testing Library, Playwright | Unit, component and end-to-end |
| CI | GitHub Actions | Automated quality gates |
| Observability | Structured logs, health endpoints, Sentry-compatible errors | Start lean; metrics stack later |
| API contract | FastAPI OpenAPI | Typed, documented API |

Version facts verified on 27 December 2026:

- Next.js 16 is Active LTS (released Oct 21, 2025); Next.js 17 has not shipped yet. Production should use Active or Maintenance LTS rather than Canary. Re-verify the [Next.js Support Policy](https://nextjs.org/support-policy) before each release.
- PostgreSQL 19 was released on November 19, 2026. PostgreSQL 18 remains the conservative production baseline: qualify major upgrades and extensions (including pgvector) in staging before adoption. See [PostgreSQL versioning policy](https://www.postgresql.org/support/versioning/).
- Python 3.14 is the current stable feature release (since Oct 7, 2025); Python 3.13 is security-only. New projects start on 3.14 unless a dependency blocks it. See [Python 3.14 What's New](https://docs.python.org/3/whatsnew/3.14.html).
- Redis licensing changed after 7.2: Redis 7.4+/8 are RSALv2/SSPLv1(/AGPLv3). For commercial appliance bundling, default to Valkey (BSD-3) or Redis 7.2.x, or delay the decision with a PostgreSQL-backed queue. See [Redis licenses](https://redis.io/legal/licenses) and [Valkey](https://github.com/valkey-io/valkey).

## 1.2 Avoid for MVP

Do not start with microservices, Kubernetes, Kafka, service mesh, MongoDB as a second primary database, Elasticsearch, a separate vector database, an OLAP warehouse, autonomous multi-agent execution, or an AI-generated SQL/code engine. Add infrastructure only when measured requirements justify it.

---

# 2. Architecture Goals and Quality Attributes

- Accurate, auditable ERP transactions.
- Single deployable product for client-owned server/VM and appliance.
- Local-first AI option with policy-controlled cloud escalation.
- Workspace/company/branch isolation.
- Customer adaptation through configuration, not code forks.
- Straightforward backup, restore, update and support.
- Maintainable by a small team.

Initial targets to validate (not guarantees):

| Attribute | Initial target |
|---|---|
| Common CRUD API | P95 < 500 ms under agreed test load |
| Standard dashboard | P95 < 5 seconds under agreed data volume |
| Transaction correctness | Atomic posting; no silent partial commit |
| Audit | Actor, timestamp, entity, action, correlation ID for critical events |
| Isolation | Automated cross-tenant/company/branch security tests |
| Backup | Daily automated backup and periodic restore drill |
| AI grounding | Evidence for factual answers; abstain if evidence insufficient |
| Recovery | RPO/RTO agreed per customer and proven by drills |

---

# 3. High-Level Architecture

```mermaid
flowchart TB
 U[Users] --> RP[Reverse Proxy + TLS]
 RP --> WEB[Next.js]
 WEB --> API[FastAPI]
 API --> IAM[Identity + RBAC + Tenant Scope]
 API --> ERP[ERP Domain Modules]
 ERP --> PG[(PostgreSQL)]
 API --> DOC[Document Storage]
 API --> JOB[Job Queue]
 JOB --> WORKER[Worker]
 WORKER --> PG
 WORKER --> DOC
 API --> AI[AI Gateway]
 AI --> LOCAL[Local Model Runtime]
 AI --> CLOUD[Approved Cloud AI]
 AI --> RAG[Permission-filtered RAG]
 RAG --> PG
 API --> AUDIT[Audit Events]
 AUDIT --> PG
```

## 3.1 Logical boundaries

**ERP Core:** master data, sales, purchasing, inventory, finance, workflow and approvals.

**AI & Intelligence:** provider routing, prompt versions, RAG, evidence, approved read-only tools, draft generation and usage metering.

**Adaptive Configuration:** schema registry, SOP parsing, validation, conflict detection, simulation, approval, activation, versioning and rollback.

**Platform:** identity, tenant scope, documents, audit, jobs, integrations, licensing, updates, health and backup.

## 3.2 Deployment topology

MVP single-node deployment:

```text
Client LAN
└── KERJAI server
    ├── Caddy (HTTPS reverse proxy)
    ├── Next.js web
    ├── FastAPI API
    ├── Worker
    ├── PostgreSQL
    ├── Valkey/Redis (when enabled)
    ├── Ollama (optional local AI)
    ├── Persistent document volume
    └── Backup process
```

The same topology runs on a customer Linux VM/server or Lenovo appliance. A future enterprise topology may separate database, workers, object storage, GPU inference and application replicas. Do not add Kubernetes solely for appearance.

---

# 4. Frontend Architecture

## 4.1 Stack and conventions

- Next.js 16 App Router, supported React release, TypeScript strict mode.
- Tailwind CSS and shadcn/ui.
- React Hook Form + Zod for form UX.
- TanStack Query for API server state.
- TanStack Table for large grids where justified.
- Recharts for ordinary dashboard charts.
- Playwright for E2E; Vitest and React Testing Library for component tests.

Responsive policy (per Sitemap §11 and PRD §6.4): desktop-first for complex ERP transactions; tablet-friendly for warehouse and approval tasks; mobile web for dashboards, approvals, notifications and AI Q&A. **No native mobile app in the MVP** — responsive web only, i18n-ready.

Language policy: all user-facing UI strings are Bahasa Indonesia with localization-ready structure (PRD §7.5). Code identifiers and technical comments are English. Documents may be Indonesian or English; never mix languages inside one user-facing string.

Suggested structure:

```text
frontend/
├── app/
│   ├── (auth)/
│   └── (workspace)/
│       ├── dashboard/ sales/ purchasing/ inventory/
│       ├── finance/ operations/ reports/ documents/
│       ├── ai/ settings/
├── components/
│   ├── layout/ data-table/ forms/ charts/ ai/ shared/
├── features/
│   ├── sales/ purchasing/ inventory/ finance/
│   ├── approvals/ reporting/ adaptive-config/
├── lib/
│   ├── api-client/ auth/ permissions/ validation/
└── tests/
```

Rules:
- Frontend validation is for user experience; backend validation is authoritative.
- Do not put accounting, costing or stock rules only in React.
- Hidden menus are not security controls; APIs authorize every request.
- Money uses decimal-safe values, never binary floating point.
- URL query parameters represent shareable filters and saved-view state.
- Use local component state for UI and TanStack Query for server state; avoid a giant global store.
- FastAPI remains the authoritative business API; do not make Next.js Server Actions the ERP transaction layer.

---

# 5. Backend Architecture

## 5.1 Stack

Python 3.14 (pinned minor), FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, psycopg 3, Pytest, Ruff. Use mypy or Pyright where it improves reliability.

FastAPI's official project template documents a compatible ecosystem including FastAPI, Pydantic, PostgreSQL, frontend tooling, Docker Compose and tests: [FastAPI project generation](https://fastapi.tiangolo.com/project-generation/).

## 5.2 Modular monolith structure

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py database.py security.py
│   │   ├── tenant_context.py permissions.py errors.py
│   ├── modules/
│   │   ├── identity/ workspace/ master_data/
│   │   ├── sales/ purchasing/ inventory/ finance/
│   │   ├── workflow/ documents/ reporting/
│   │   ├── ai/ adaptive_config/ audit/ licensing/
│   ├── shared/
│   │   ├── money.py numbering.py pagination.py events.py
│   └── workers/
├── migrations/
└── tests/ (unit, integration, security, contract)
```

Each module owns models, schemas/DTOs, repository, service/use cases, router, permissions and tests. Cross-module writes must go through public service interfaces, not direct table manipulation.

## 5.3 Domain service rule

Critical actions are backend use cases, e.g. `post_goods_receipt`, `confirm_delivery`, `post_sales_invoice`, `allocate_customer_receipt`, `post_stock_adjustment`, `approve_purchase_order`, `activate_policy_version`.

Each use case must:
1. resolve authenticated user and tenant/company/branch scope;
2. check permissions and segregation of duties;
3. load current state;
4. validate domain invariants;
5. commit atomic database changes;
6. write audit/domain events;
7. return authoritative result.

---

# 6. Database & Data Architecture

## 6.1 PostgreSQL 18

Use PostgreSQL 18 (pinned supported minor) for the first production baseline. Qualify major upgrades and extensions in staging before production.

Why:
- relational integrity and transactions;
- indexes and mature query planner;
- JSONB for bounded extensibility;
- row-level security as defense-in-depth;
- pgvector for initial RAG.

PostgreSQL 19 shipped on November 19, 2026. Upgrading to 19 requires a staging qualification pass covering pgvector compatibility, extension versions, query-plan regressions and backup/restore — record results before any production upgrade.

## 6.2 Modelling rules

- Relational tables for financial, inventory and operational facts.
- JSONB only for bounded metadata, custom attributes and configuration payloads.
- UUID internal IDs; business document numbers are separate.
- Money: `NUMERIC(precision, scale)` plus explicit currency.
- Quantity: defined precision and unit-of-measure rules.
- Store timestamps in UTC; render in workspace timezone.
- Tenant-owned rows carry workspace/company scope.
- Foreign keys and unique constraints enforce integrity.
- Posted transactions are immutable; correct by reversal/adjustment.
- Stock ledger and journal are append-oriented.
- Never use AI summaries as authoritative balances.

## 6.3 Multi-tenancy

Initial model: shared database and schema with explicit `workspace_id`, `company_id` and optional `branch_id`.

Required:
- tenant scope derived from authenticated session, never trusted from request body;
- scope-aware repositories and composite unique constraints;
- cross-tenant and cross-branch automated tests;
- PostgreSQL RLS as defense-in-depth where practical;
- dedicated database/instance can be offered to enterprise customers later.

## 6.4 Transaction integrity

- Atomic DB transaction for each posting operation.
- Row locking or concurrency-safe updates for inventory/financial records.
- Idempotency keys for retryable commands.
- Unique constraints prevent duplicate posting.
- Audit event committed with transaction where feasible.
- Transactional outbox for reliable asynchronous side effects.
- Avoid network calls while holding database locks.

## 6.5 Reporting

Start with indexed operational tables, curated SQL views/materialized views, and an approved metric/report catalog. Add replicas or a separate analytical store only after profiling.

**Never execute arbitrary AI-generated SQL against production.** Natural-language questions map to approved metrics, dimensions, filters and report definitions.

## 6.6 Vector search

Use pgvector initially. Store chunk metadata: document/version, page/section, workspace/company scope, ACL, classification, embedding model/version and ingestion status. Apply permission filtering **before** retrieved content enters the LLM context.

---

# 7. ERP Domain Rules

## 7.1 Inventory

- Stock movement is recorded as immutable ledger events.
- Goods receipt increases stock only when posted.
- Delivery/issue decreases stock only when posted.
- Transfer creates linked source and destination events.
- Adjustment requires reason and authorization.
- Negative stock is an explicit company policy (default: blocked — see Open Decisions Register OD-02).
- FIFO/moving average costing is an open decision (OD-02); do not claim valuation/margin is final until approved.

## 7.2 Finance

- Decimal arithmetic and explicit currency.
- AR/AP documents and allocations are traceable.
- Journal entries balance before posting.
- Posting follows approved accounting mappings.
- Posted journals are immutable; corrections use reversal/adjustment.
- Fiscal period and close controls are explicit.
- Indonesian tax rules require reviewed requirements (OD-03); AI cannot infer or activate tax logic from SOP.
- Do not advertise formal P&L/Balance Sheet as authoritative until GL and reconciliation are complete (OD-01).

## 7.3 Workflow

- Approval routing is deterministic backend policy.
- Segregation of duties prevents self-approval where required (OD-06).
- Policy version is captured at the relevant decision.
- AI may explain or draft; it cannot approve or bypass authority.

---

# 8. AI & Hybrid Intelligence

## 8.1 Core rule

**LLM interprets and assists; deterministic application services decide and execute.**

LLM is never the authority for balances, stock quantities, invoice totals, tax, journals, costing, authorization, approval, policy activation or arbitrary DB mutation.

## 8.2 AI Gateway

One internal gateway handles:
- local/cloud provider abstraction;
- model/task routing;
- prompt versioning;
- timeout, retry and rate limits;
- usage/cost metering;
- data classification, minimization and redaction;
- structured output validation;
- allowlisted tools;
- evidence collection and audit.

Feature modules must not call provider SDKs directly.

## 8.3 Local AI

Use Ollama for the first Lenovo prototype due to simple local model serving. Keep it on localhost/private container network; only the AI Gateway may call it. Never expose its API publicly.

- Benchmark model size/quantization against actual CPU/RAM/GPU (OD-07).
- Verify model license and commercial-use terms before bundling.
- Pin model version and checksum.
- Protect model files and logs.
- Document update and rollback.
- Evaluate vLLM later for GPU-heavy deployments; it is not required for the first appliance.

## 8.4 Cloud AI routing

Before cloud transmission:
1. classify task/data;
2. check company policy (OD-21);
3. enforce user permissions;
4. minimize/redact data;
5. select approved provider;
6. record provider/model/usage metadata.

If cloud is prohibited or unavailable, do not silently send sensitive data to cloud as fallback.

## 8.5 RAG pipeline

```text
Upload -> file security/type validation -> OCR/text extraction
-> human correction if needed -> chunking + metadata -> embedding
-> pgvector -> permission-filtered retrieval -> relevance threshold
-> LLM answer + citations -> evidence validation / abstention
```

AI cannot access more than the requesting user. Every factual answer should cite source records/documents where possible and disclose insufficient evidence.

## 8.6 AI tools

Initial tools:
- read-only metric/report query;
- read-only transaction lookup;
- document search;
- draft creation;
- navigation/deep link.

Mutating tools require explicit schema, user confirmation, normal backend authorization, domain validation, audit and idempotency. No unrestricted shell, Python, SQL, filesystem or HTTP tools in production.

## 8.7 Adaptive configuration

SOP-to-policy flow:
1. ingest;
2. extract candidate clauses;
3. map only to supported config schema;
4. show source clause and proposed values;
5. schema and conflict validation;
6. simulation/dry-run;
7. authorized human approval;
8. activate immutable version;
9. audit and rollback.

Never generate per-customer code, SQL migrations or DB schema changes from uploaded SOP.

## 8.8 AI answer contract (canonical)

The AI answer payload follows PRD §9.5 (canonical). Every AI response over `/api/v1/ai` must carry:

`answer_text`, `answer_type` (fact / inference / recommendation), `metric_refs`, `record_refs`, `document_refs`, `filters`, `period`, `as_of`, `data_freshness`, `limitations`, `model/provider`, `policy_decision`, `usage_cost`.

Exact wire schema is finalized in the API ADR; field semantics must not be narrowed or renamed unilaterally by implementation code.

---

# 9. Documents, Jobs, Cache & Integrations

## 9.1 Document storage

Start with persistent local volume behind a storage adapter; add S3-compatible object storage when needed. Keep metadata/ACL in PostgreSQL. Validate MIME type, size, checksum and malware status. Serve files through authenticated endpoints, never public filesystem paths.

## 9.2 Background jobs

Start with a PostgreSQL-backed job table (simplest, license-free). Introduce **RQ + Valkey 8.x (BSD-3)** — or Redis 7.2.x (BSD) if product owner prefers upstream Redis — when asynchronous workload requires it:
- OCR/extraction;
- bulk imports/exports;
- embeddings;
- scheduled reports;
- notifications;
- integration sync.

Redis 7.4+ and Redis 8 are RSALv2/SSPLv1(/AGPLv3) licensed; bundling them in the commercial appliance requires an explicit license decision (ADR-013, pending).

Jobs must be idempotent, retry with backoff, expose failed-job status and carry correlation IDs. Critical posting must not depend on an untracked background task.

## 9.3 Cache

Valkey/Redis is optional initially. Use for jobs, short-lived cache and rate limits. PostgreSQL remains source of truth.

## 9.4 Integrations

Start with CSV/XLSX import/export and a few validated connectors. Use scoped credentials encrypted at rest, webhook signatures, replay protection, sync cursors, idempotency and failed-sync visibility. Third parties never connect directly to the database.

---

# 10. Identity, Authorization & Security

## 10.1 Authentication

MVP: application-managed accounts, Argon2id password hashing, secure session/refresh rotation, HttpOnly/Secure/SameSite cookies where appropriate, password reset tokens, session revocation and login audit. Add MFA for privileged users early (policy per OD-22). Keep an OIDC seam for future Microsoft Entra ID/Google Workspace; do not build an identity provider.

## 10.2 Authorization

RBAC plus scope attributes:
- role grants capabilities;
- workspace/company/branch scope limits records;
- document ACL protects sensitive files;
- field-level restrictions for selected sensitive fields;
- every API endpoint checks authorization;
- approval checks segregation of duties.

## 10.3 Security baseline

- TLS at reverse proxy.
- Secrets never committed; restrictive secret files or secret manager.
- Encrypted backups and sensitive document storage.
- Least-privilege DB/container accounts.
- Parameterized SQL; no user SQL concatenation.
- CSRF protection when cookie sessions are used.
- CORS allowlist and rate limits.
- Upload validation and malware scanning.
- Dependency/container scanning in CI.
- No unsanitized production data in development.
- Remote support via named accounts, MFA, time-limited access and audit.

## 10.4 Audit events

Record login/session events; permission changes; critical master changes; transaction submit/approve/reject/post/reverse; stock/journal events; sensitive export/download; AI provider routing/tool execution; policy draft/activation/rollback; integration changes; backup/restore and system administration.

Audit logs should be append-oriented and access-controlled. Do not call them tamper-proof merely because they are stored in PostgreSQL.

---

# 11. API Design

- REST/JSON under `/api/v1`.
- OpenAPI generated by FastAPI.
- UUID resource IDs.
- Consistent pagination/filter/sort/error envelope (see docs/05-api-conventions.md).
- Idempotency key for posting and retry-sensitive commands.
- Correlation ID propagated through API, jobs and logs.
- ISO 8601 UTC timestamps; explicit currency.
- Optimistic concurrency (version/ETag) for editable records where useful.
- Explicit command endpoints for state transitions; never generic arbitrary status update.

Example:

```text
GET    /api/v1/sales/orders
POST   /api/v1/sales/orders
GET    /api/v1/sales/orders/{id}
PATCH  /api/v1/sales/orders/{id}       # draft only
POST   /api/v1/sales/orders/{id}/submit
POST   /api/v1/sales/orders/{id}/approve
POST   /api/v1/sales/orders/{id}/reject
```

AI boundary:

```text
POST /api/v1/ai/conversations
POST /api/v1/ai/conversations/{id}/messages
GET  /api/v1/ai/conversations/{id}
GET  /api/v1/ai/messages/{id}/evidence
POST /api/v1/ai/drafts/{id}/confirm
```

AI response structure follows the canonical contract in §8.8 / PRD §9.5: answer, answer type (fact/interpretation/recommendation), metric/record/document references, filters, period, as-of, data freshness, limitations, model/provider, policy decision, usage cost, and abstention/limitation reason.

---

# 12. Deployment & DevOps

## 12.1 Runtime

Use a supported Linux LTS server, Docker Engine + Compose, Caddy, persistent volumes and production-specific Compose configuration. Only the reverse proxy is exposed publicly; DB, Valkey/Redis and Ollama stay on internal networks.

Docker documents production Compose practices such as production overlays, restart policies and service configuration: [Docker Compose in production](https://docs.docker.com/compose/how-tos/production/).

## 12.2 Illustrative topology

```yaml
# Illustrative only; pin exact tags/digests before production.
services:
  proxy:
    image: caddy:<pinned-version>
  web:
    image: kerjai-web:<release-tag>
  api:
    image: kerjai-api:<release-tag>
  worker:
    image: kerjai-worker:<release-tag>
  db:
    image: postgres:18
    volumes:
      - postgres_data:/var/lib/postgresql/data
  cache:
    image: valkey/valkey:<pinned-version>
  ollama:
    image: ollama/ollama:<pinned-version>
    profiles: ["local-ai"]
```

Production checklist: pin images, configure secrets/health checks/resource limits, non-root containers where supported, expose only proxy, backup before migration, test upgrade and rollback.

## 12.3 CI/CD

PR pipeline: lint/format, type checks, unit tests, migration checks, dependency/container scans, PostgreSQL integration tests, build images and E2E smoke tests.

AI-related changes additionally run:
- golden dataset regression (PRD §10.2) — numeric correctness, filters/period, evidence coverage, permission compliance, abstention behavior;
- adversarial prompt-injection and RAG permission-filtering tests (PRD §10.1 suites 9-10).

Release: immutable images, backup, controlled migration, deploy, health check, smoke tests, rollback plan. Never auto-deploy unreviewed AI-generated code to customer production.

## 12.4 Backup & restore

Daily PostgreSQL and document backups, encrypted off-device copy where permitted, success monitoring, periodic restore drills, documented RPO/RTO per service tier (OD-08), backup before upgrades. A backup never restored is not a proven recovery plan.

---

# 13. Lenovo Smart Office Hardware

Hardware is a deployment appliance, not a promise that every ThinkCentre runs large models quickly.

| Tier | Indicative starting target | Role |
|---|---|---|
| Software-only | Customer supported Linux VM/server | Customer supplies compute |
| Smart Office Standard | Business CPU, 32 GB RAM, 1 TB NVMe, Gigabit Ethernet; UPS recommended | ERP + documents + light local AI/cloud AI |
| Smart Office Pro | 64 GB+ RAM, 2 TB NVMe, stronger CPU; discrete GPU only if benchmarked | Higher local AI load |
| Enterprise | Sized from workload; separate GPU/DB/worker may be needed | Larger concurrency, HA, advanced governance |

These are design targets, not Lenovo-certified configurations or concurrent-user guarantees. Confirm exact SKU, CPU, memory expansion, storage, thermals, warranty and local availability (OD-11).

Before capacity claims, test 5/10/20/30 concurrent ERP users; CRUD/posting latency; dashboard/report latency; import/export; OCR throughput; RAG relevance/latency; local tokens/sec; CPU/RAM/I/O; cloud fallback cost; internet outage; backup/restore. Employee count alone is not a capacity metric.

---

# 14. Repository & Engineering Workflow

```text
kerjai/
├── frontend/
├── backend/
├── infra/compose/ caddy/ scripts/ backup/
├── docs/
│   ├── ssot/            # Blueprint SSoT (layer 1)
│   ├── prd/             # PRD & User Stories (layer 2)
│   ├── ard/             # ARD/Tech Stack + ADR files (layer 3)
│   ├── ux/              # Sitemap & User Flow
│   ├── adr/             # ADR-00x-<slug>.md, one file per decision
│   ├── api/             # API conventions & OpenAPI snapshots
│   ├── data-dictionary/ # canonical entities (PRD §8 until physical schema is locked)
│   ├── runbooks/        # deployment, backup, restore, incident
│   ├── reviews/         # document review records
│   ├── ecc-templates/   # ECC workflow artifact templates
│   └── ecc/             # per-task ECC artifacts (brief/plan/review/laporan/lessons)
├── scripts/
├── .opencode/           # OpenCode commands + agents (ECC workflow)
├── AGENTS.md            # agent entry rules (auto-loaded by OpenCode)
├── .github/workflows/
├── .env.example
└── README.md
```

Standards:
- bounded feature branches and reviewed PRs;
- schema changes only through Alembic migrations;
- tests for every transaction state transition;
- update permission matrix and audit requirements for every new module;
- every AI tool has schema, permission, confirmation and audit design;
- every config schema is versioned and validated;
- demo data separated from production;
- no secrets in repository;
- record material technical decisions as individual ADR files in `docs/adr/` (one decision per file; table §16 is only the index);
- engineering work runs through the ECC workflow (`/ecc-prep` → `/ecc-plan` → `/ecc-execute` → `/ecc-review` → `/ecc-laporan`).

AI coding agents may scaffold, implement approved requirements and generate tests/migrations for review. They may not invent accounting/tax/costing rules, weaken authorization, bypass service layers, create customer-specific schema forks, auto-merge or deploy unreviewed code.

---

# 15. Implementation Sequence

## Phase 0 — Foundation
- repo, CI, frontend shell, FastAPI app;
- PostgreSQL and migrations;
- identity, workspace, roles and scope;
- audit framework;
- Compose deployment;
- backup/restore baseline.

Exit: login, isolation tests, migration and restore tests pass.

## Phase 1 — Distribution ERP
- master data;
- PO and goods receipt;
- SO and delivery;
- stock ledger;
- sales invoice and customer receipt;
- supplier invoice and AP;
- approval/work inbox;
- standard dashboard and reports.

Exit: purchase-to-stock and sales-to-cash reconcile end-to-end.

## Phase 2 — AI Intelligence
- AI Gateway;
- Ollama local adapter and one approved cloud adapter;
- pgvector RAG with permission filtering;
- document extraction review;
- contextual assistant;
- approved metric catalog and natural-language reporting;
- usage/cost logs;
- golden dataset + regression harness (PRD §10.2);
- license/entitlement offline stub (FR-103) before commercial pilot.

Exit: evidence-grounded answers, permission tests, adversarial prompt-injection tests, golden dataset regression, safe abstention and routing policy tests pass.

## Phase 3 — Adaptive Configuration
- config registry/schema;
- SOP parsing and draft/diff UI;
- validation/conflict checks;
- simulation;
- approval, activation, versioning and rollback;
- schema-driven saved views.

Exit: no config can bypass validation/approval; historical transactions retain policy version.

## Phase 4 — Enterprise readiness
Only when demand requires: SSO/OIDC, AD/LDAP, HA/DR, dedicated DB/GPU nodes, integration expansion, SLA, centralized monitoring and independent security assessment.

---

# 16. ADR Summary

ADR files live in `docs/adr/ADR-00x-<slug>.md` (one decision per file, with context/decision/consequences/revisit triggers). This table is the index.

| ADR | Decision | Rationale | Revisit when |
|---|---|---|---|
| 001 | Modular monolith | Small team and simpler deployment | Independent scaling/team ownership |
| 002 | Next.js 16 + TypeScript | Supported LTS React ecosystem | Support policy changes / Next.js 17 ships |
| 003 | FastAPI + Python 3.14 | API validation and AI ecosystem | Profiling identifies bottleneck; dependency conflicts |
| 004 | PostgreSQL 18 | Mature supported relational DB | Extension/feature requires newer major (PG 19 qualified in staging) |
| 005 | pgvector initially | Fewer operational components | Retrieval scale requires separate store |
| 006 | Ollama initially | Simple local model runtime | GPU serving needs different runtime |
| 007 | PostgreSQL-backed jobs first; Valkey/Redis when needed | Simple asynchronous jobs, license-safe default | Throughput/reliability outgrows it |
| 008 | Docker Compose | Single-node appliance deployment | Multi-node HA required |
| 009 | RBAC + scope | SME-to-enterprise access model | More complex policy needs |
| 010 | Approved metric catalog | Prevent arbitrary AI SQL | Safety boundary remains |
| 011 | Config schema, not generated code | Avoid forks and instability | New supported config capability |
| 012 | Immutable ledgers + correction events | Auditability | Do not replace with mutable-only balances |
| 013 (PENDING) | Job queue runtime license: Valkey 8.x (BSD) vs Redis 7.2.x (BSD) vs Redis 8 (AGPL) vs PostgreSQL-only | Commercial appliance bundling requires explicit license decision | Decide before Phase 1 workers ship |

---

# 17. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| ERP scope too broad | Deliver distribution workflows end-to-end; defer advanced modules |
| Accounting rules undefined | Get reviewed accounting policy before posting implementation |
| AI hallucination | Deterministic metrics, evidence, schema validation and abstention |
| Cross-tenant leak | Scope enforcement, RLS defense-in-depth, automated tests |
| Local model slow | Benchmark each SKU; cloud only under customer policy |
| Single-node failure | Tested backup/restore, UPS, recovery runbook |
| Upgrade breaks client | Versioned images, migration tests, backup, rollback |
| Customization becomes code fork | Config registry and supported extension points |
| Provider changes | Adapter, model/prompt versioning and regression evaluation |
| Third-party license drift (Redis-style events) | BSD/MIT-first dependency policy; license review gate in CI; ADR before bundling |

---

# 18. Decisions Required Before Production

Product Owner and technical owner must sign off:
1. Full GL vs subledger scope, journal mappings and financial statements.
2. Inventory costing and negative-stock policy.
3. Indonesian tax and invoice numbering requirements.
4. Multi-company/branch behavior.
5. Data retention, deletion and backup location.
6. Local/cloud AI classification and provider policy.
7. MFA and remote support access.
8. Hardware SKU and benchmark.
9. License activation, offline grace period and update channel.
10. RPO/RTO per service tier.
11. Job queue runtime licensing: Valkey (BSD) vs Redis (RSAL/SSPL/AGPL) — ADR-013.
12. Python minor target (3.14 recommended) and fallback rules.

Coding agents must not fill these gaps with assumptions. This list mirrors the Open Decisions Register (`docs/04-open-decisions-register.md`), which remains the canonical tracking table.

---

# 19. Architecture Acceptance Checklist

- [ ] Modular monolith boundaries approved.
- [ ] Frontend/backend stack approved and versions pinned.
- [ ] PostgreSQL and extension compatibility tested.
- [ ] Tenant/company/branch model documented.
- [ ] RBAC and document ACL documented.
- [ ] Inventory and finance posting rules signed off.
- [ ] Audit event catalog approved.
- [ ] AI Gateway/tool allowlist approved.
- [ ] RAG permission filtering tested.
- [ ] Local/cloud routing policy approved.
- [ ] Compose deployment works on reference Linux host.
- [ ] Backup/restore drill passes.
- [ ] Hardware benchmark completed before capacity claims.
- [ ] CI blocks failed migrations and vulnerable dependencies.
- [ ] Release and rollback runbooks documented.
- [ ] Job queue license decision recorded (ADR-013).
- [ ] Golden dataset regression harness exists before AI features ship.

---

# 20. Official References

- [Next.js Support Policy](https://nextjs.org/support-policy) — Active/Maintenance LTS policy (16.x Active LTS since Oct 21, 2025).
- [Next.js Deployment](https://nextjs.org/docs/app/getting-started/deploying) — Node.js and Docker deployment.
- [PostgreSQL Versioning Policy](https://www.postgresql.org/support/versioning/) — supported versions and lifecycle.
- [PostgreSQL 19 release announcement (Nov 19, 2026)](https://www.postgresql.org/about/news/) — basis for upgrade qualification.
- [PostgreSQL Documentation](https://www.postgresql.org/docs/) — database operations.
- [FastAPI Project Generation](https://fastapi.tiangolo.com/project-generation/) — official reference stack.
- [Python 3.14 What's New](https://docs.python.org/3/whatsnew/3.14.html) — current stable feature release (Oct 7, 2025).
- [Docker Compose in Production](https://docs.docker.com/compose/how-tos/production/) — production deployment guidance.
- [Ollama](https://ollama.com/) — local model runtime; verify security and operational settings for pinned release.
- [pgvector](https://github.com/pgvector/pgvector) — vector search extension.
- [Redis licenses](https://redis.io/legal/licenses) — RSALv2/SSPLv1/AGPLv3 tri-license for Redis 8.
- [Valkey](https://github.com/valkey-io/valkey) — BSD-3-Clause Linux Foundation fork of Redis 7.2.4.

---

# 21. Change Log

## v1.1 — 27 Desember 2026
- Applied review findings from KERJAI_ARD_Review_v1.0.md (F-01 s.d. F-12).
- F-02: job queue default changed to PostgreSQL-backed table first; Redis 7.x replaced with Valkey 8.x (BSD) or Redis 7.2.x pending license decision (ADR-013, PENDING); Redis licensing risk added to §17.
- F-03: Python target updated to 3.14 (pinned minor) with explicit 3.13 fallback rule.
- F-05: canonical AI answer contract §8.8 aligned to PRD §9.5 full field list.
- F-06: golden dataset regression + adversarial prompt-injection tests added to Phase 2 deliverables/exit and §12.3 CI.
- F-07: license/entitlement offline stub (FR-103) added to Phase 2.
- F-08: ADR file convention defined (docs/adr/, one file per decision); §16 marked as index only; ADR-013 (PENDING) added.
- F-09: responsive/mobile policy added to §4 (no native app in MVP).
- F-10: language policy added to §4 (UI Bahasa Indonesia, code comments English).
- F-11: hierarchy note added (ARD = SAD/ADR layer of Blueprint §0.2).
- §18 extended with decisions 11-12; §19 checklist extended; §20 references updated (PG 19, Python 3.14, Redis licenses, Valkey).
- Repository layout §14 updated: docs/ssot|prd|ard|ux|adr, docs/ecc + .opencode + AGENTS.md (ECC workflow kit).

## v1.0 — 27 December 2026
- Establish modular monolith baseline.
- Select Next.js 16 Active LTS, TypeScript, FastAPI, PostgreSQL 18 and Docker Compose.
- Define ERP boundaries, transaction integrity and reporting safety.
- Define AI Gateway, hybrid routing, RAG and adaptive configuration governance.
- Define tenant isolation, security, deployment, backup and Lenovo appliance sizing.
- Add implementation phases, ADR summary, risks and production decision checklist.
