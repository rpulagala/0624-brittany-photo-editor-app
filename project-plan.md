# Technical Project Plan — Hair Restoration & Wig Business Management Platform

Source: `project-spec.txt`

## 0. Implementation Status (as of 2026-06-24)

Phase 1 is fully wired up, plus most of Phase 2's AI/reporting features. 100 backend tests (pytest) and 23 frontend E2E tests (Playwright) passing. See `README.md` for how to run everything.

### Built and wired up

| Area | What's done | Key files |
|---|---|---|
| CRM | Customer CRUD, status pipeline, role-scoped views | `app/api/v1/customers.py` |
| Photo Management | Presigned-upload flow; before/simulation/result categories with subtype validation | `app/api/v1/photos.py` |
| Appointment Management | CRUD, status transitions, Day/Week/Month calendar UI | `app/api/v1/appointments.py`, `frontend/src/components/AppointmentCalendar.tsx` |
| Automated Communication | Admin-managed message templates; manual send via Twilio/SendGrid (real RBAC + validation, 503 until credentials exist) | `message_templates.py`, `messages.py` |
| Progress Tracking | Chronological timeline merging photos + appointments; PDF reports via reportlab returned directly to the requester | `progress_timeline.py`, `reports.py` |
| Consultation Notes | Stylist/admin-authored, staff-only visibility (not customer-facing) | `consultation_notes.py` |
| BI Dashboard | Customer metrics (new leads, conversions, active, returning) + Appointment metrics (scheduled, completed, no-show rate) — both derived from existing data, admin-only | `dashboard.py` |
| AI — Message Generation | Real Anthropic Claude integration; drafts SMS/email for staff review before sending | `message_generation.py` |
| AI — Customer Risk Detection | Implemented as a deterministic rules engine (overdue appointments, no recent contact, stalled leads), not an LLM call — see §8 for why | `risk_detection.py` |

### Not yet built

- **Auth provider** (Clerk vs Auth0 — undecided): `get_current_user` returns 501 without it; every RBAC rule above is implemented and tested by overriding this dependency, not by a real login flow.
- **Storage** (S3 vs Cloudflare R2 — undecided): photo/report storage calls return 503 until configured; the primary actions (upload confirm, PDF download) still succeed since they don't depend on storage.
- **Twilio / SendGrid / Anthropic credentials**: message sending and AI drafting are fully wired end-to-end but return 503 without real keys.
- **Reminder dispatch job** (`workers/reminder_scheduler.py`): automated SMS/email reminders are stubbed, not scheduled.
- **Revenue tracking** (`revenue_records` table — not built): Revenue and Retention (incl. CLV) dashboard metrics are placeholders pending this.
- **AI — Consultation Summary, Follow-Up Recommendations**: not built.
- **Customer-facing portal**: the `customer` role's RBAC is fully implemented and tested everywhere above, but there's no customer-facing frontend yet (`frontend/src/app/(customer)/portal` is still the original placeholder).
- **Admin-approved export workflow**: not built.
- **Phase 3** (mobile app, WhatsApp, multi-location): not started.

---

## 1. System Overview

A multi-tenant-capable (single-clinic-first) web platform for hair restoration clinics and wig studios to manage the full customer lifecycle: leads, consultations, photo documentation, appointments, automated communications, progress tracking, and business analytics. Photo *editing/simulation* is performed manually by stylists outside the platform and uploaded as final images — the platform never generates or alters images itself.

### 1.1 Architecture

```
┌─────────────────┐      HTTPS/REST       ┌──────────────────┐
│  Next.js (TS)    │ ───────────────────▶ │  FastAPI Backend  │
│  Vercel          │ ◀─────────────────── │  Railway/Render   │
└─────────────────┘                       └──────────────────┘
        │                                          │
        │ Auth redirect/session                    │
        ▼                                          ▼
┌─────────────────┐                       ┌──────────────────┐
│ Clerk / Auth0    │                       │  PostgreSQL       │
└─────────────────┘                       └──────────────────┘
                                                    │
                                                    ▼
                                          ┌──────────────────┐
                                          │ S3 / Cloudflare R2│
                                          │ (encrypted photos)│
                                          └──────────────────┘
                                                    │
                                  ┌─────────────────┼──────────────────┐
                                  ▼                 ▼                  ▼
                            ┌──────────┐      ┌──────────┐      ┌──────────┐
                            │ Twilio   │      │ SendGrid │      │ AI (LLM) │
                            │ (SMS)    │      │ (Email)  │      │ Provider │
                            └──────────┘      └──────────┘      └──────────┘
```

- **Frontend**: Next.js App Router + TypeScript + Tailwind CSS, deployed on Vercel.
- **Backend**: Python FastAPI, REST API, deployed on Railway or Render.
- **Database**: PostgreSQL with versioned migrations (Alembic).
- **Storage**: AWS S3 or Cloudflare R2 for photo binaries, server-side encryption (SSE), private buckets with signed URLs only.
- **Auth**: Clerk or Auth0 — handles login, password reset, MFA, session/JWT issuance.
- **Messaging**: Twilio (SMS), SendGrid (Email), WhatsApp Business API (Phase 3, optional).
- **AI**: LLM provider (Claude) called server-side only, never exposed to client directly.

### 1.2 Clean Architecture Layering (Backend)

```
app/
  api/            # FastAPI routers — HTTP layer only, request/response schemas
  services/       # Business logic (use cases): CRM, photos, scheduling, messaging, reports, AI
  repositories/   # Data access layer — SQLAlchemy queries, no business logic
  models/         # SQLAlchemy ORM models
  schemas/        # Pydantic request/response models
  core/           # config, security, RBAC, dependency injection
  integrations/   # Twilio, SendGrid, S3/R2, AI provider, Clerk/Auth0 clients
  workers/        # background jobs (reminders, risk detection) — e.g. Celery/RQ or APScheduler
  migrations/      # Alembic migrations
tests/
```

Dependency rule: `api` → `services` → `repositories` → `models`. Routers never touch the ORM directly; services never import FastAPI types.

---

## 2. Roles & Authorization (RBAC)

| Role | Key Permissions |
|---|---|
| Administrator | Full CRUD on customers/staff, all reports, reminder & template config, view all photos, approve & run exports |
| Hair Stylist | View assigned customers, upload simulations/after-photos, add consultation notes, schedule appointments, send messages |
| Front Desk Staff | Create customers, schedule appointments, upload documents, manage reminders, view customer records (no photo upload of simulations) |
| Customer | Upload own before-photos, view own appointments, receive messages, update own profile, view own progress timeline |

Implementation:
- Single `users` table with `role` enum (`admin`, `stylist`, `front_desk`, `customer`), enforced via FastAPI dependency (`require_role(...)`) on every endpoint.
- Row-level scoping: stylists/front-desk see only customers assigned to their clinic location (Phase 3 multi-location) or all (Phase 1, single location); customers see only their own record — enforced in the repository layer, not just the API layer, to avoid IDOR.
- Every privileged action (export, photo view by admin, message send) is recorded in the audit trail (§7).

---

## 3. Data Model (PostgreSQL)

Core entities derived from spec. Foreign keys use UUID primary keys.

Built: `users`, `customers`, `photos`, `appointments`, `consultation_notes`, `messages`, `message_templates`, `audit_logs`, `reports`, `ai_outputs`. Not built: `reminder_rules`, `revenue_records` (see §0).

```
users (id, role, name, email, phone, password_hash[managed by Clerk/Auth0], mfa_enabled, created_at)

customers (
  id, user_id (nullable FK -> users, set once customer has portal login),
  name, phone, email, address, date_of_birth,
  referral_source, consultation_date,
  hair_loss_stage, treatment_interest,
  status ENUM(lead, consultation_scheduled, active_customer, maintenance_customer, inactive_customer),
  assigned_stylist_id FK -> users,
  notes TEXT,
  created_by FK -> users, created_at, updated_at
)

photos (
  id, customer_id FK, category ENUM(before, simulation, result),
  subtype VARCHAR -- before: front/left/right/top/crown/hairline_closeup
                   -- simulation: conservative/moderate/premium
                   -- result: month_1/month_3/month_6/month_12/follow_up
  storage_key (S3/R2 object key), uploaded_by FK -> users,
  upload_date, notes, encrypted BOOLEAN DEFAULT true,
  created_at
)

appointments (
  id, customer_id FK, stylist_id FK -> users,
  type ENUM(consultation, wig_fitting, follow_up, maintenance_visit, hair_restoration_session),
  status ENUM(scheduled, confirmed, completed, cancelled, no_show),
  scheduled_at, duration_minutes, location_id (Phase 3),
  created_by FK -> users, created_at, updated_at
)

consultation_notes (id, customer_id FK, appointment_id FK nullable, author_id FK -> users, content TEXT, created_at)

messages (
  id, customer_id FK, channel ENUM(sms, email, whatsapp),
  template_id FK nullable, direction ENUM(outbound, inbound),
  status ENUM(queued, sent, delivered, failed),
  content TEXT, sent_by FK -> users nullable (nullable = automated),
  created_at
)

message_templates (id, name, channel, subject, body, variables JSONB, created_by, updated_at)

reminder_rules (id, name, trigger_type ENUM(appointment_upcoming, followup_due, maintenance_due), offset_days, channel, template_id FK, active BOOLEAN)

reports (id, customer_id FK, generated_by FK, pdf_storage_key, created_at) -- progress reports (Phase 2)

revenue_records (id, customer_id FK, stylist_id FK, service_type, amount, occurred_at) -- Phase 2 BI input

audit_logs (id, actor_id FK -> users, action, entity_type, entity_id, metadata JSONB, created_at)

ai_outputs (id, customer_id FK, type ENUM(consultation_summary, followup_recommendation, message_draft, risk_flag), input_ref, output TEXT, created_by FK, created_at) -- traceability for AI-generated content
```

Migrations managed via Alembic, one migration per logical schema change, reversible where practical.

---

## 4. API Design (REST, FastAPI)

Versioned under `/api/v1`. JSON request/response, Pydantic schemas, OpenAPI auto-docs.

**As implemented** (supersedes the original sketch below where they differ):

- `POST /auth/*` — not built; delegated to Clerk/Auth0 once chosen (webhook sync to local `users` table on signup).
- `GET/POST /customers`, `GET/PATCH /customers/{id}` — RBAC-scoped. ✅
- `POST /customers/{id}/photos/presign`, `POST /customers/{id}/photos` (confirm), `GET /customers/{id}/photos` — presigned S3/R2 upload pattern. ✅
- `GET/POST /appointments`, `PATCH /appointments/{id}/status` — ✅. Calendar views (day/week/month) are a frontend-only concern reading `?start=&end=` from this same endpoint, not separate routes.
- `CRUD /message-templates` (admin-only mutation), `POST /customers/{id}/messages` (send), `GET /customers/{id}/messages` (history) — ✅. `reminder_rules` CRUD not built.
- `GET /customers/{id}/progress-timeline` — ✅, synchronous read-model, no separate table.
- `POST /customers/{id}/progress-report` — ✅, synchronous, returns the PDF directly (not async); `GET /customers/{id}/progress-report` lists past reports.
- `GET /dashboard/metrics?start=&end=` — ✅, returns customer + appointment metrics together (not four separate endpoints). Revenue/retention not built.
- `GET /ai/risk-flags` — ✅ (rules engine, not LLM). `POST /ai/message-draft` — ✅ (real Anthropic call). `POST /ai/consultation-summary`, `POST /ai/followup-recommendation` — not built.
- `POST /exports/customers` — not built.

Photo uploads use presigned-URL pattern (client requests presigned PUT from backend, uploads directly to S3/R2, backend records metadata on confirm) to avoid proxying large binaries through the API server.

---

## 5. Security Requirements Mapping

| Spec Requirement | Implementation |
|---|---|
| Email login, password reset, MFA | Delegated entirely to Clerk/Auth0 — do not roll custom auth |
| Role-based access control | FastAPI dependency-based guards + repository-level scoping (§2) |
| Encrypt customer data | Postgres encryption at rest (provider-managed, e.g. RDS/Neon/Railway encryption) + TLS in transit |
| Encrypt uploaded photos | S3/R2 SSE-managed encryption, private bucket, signed URLs with short TTL, no public ACLs |
| Secure cloud storage | Bucket policy denies public access; access only via backend-issued signed URLs |
| Audit trail | `audit_logs` table; middleware/decorator on photo upload, customer update, appointment change, message send |

---

## 6. Privacy Requirements Mapping

| Spec Requirement | Implementation |
|---|---|
| Never auto-post to social media | No social integrations built; explicitly out of scope |
| Never publish customer photos | Photos never given public URLs; signed URLs only, customer-scoped |
| Never share customer info externally | No third-party data sharing integrations beyond Twilio/SendGrid (transactional only, no marketing lists sold/shared) |
| Admin approval required for exports | `exports` endpoint requires admin role + creates an approval record before file generation; logged in `audit_logs` |
| Maintain complete customer privacy | Customers can only ever query their own `customer_id`, enforced at repository layer |

---

## 7. Automated Communication & Reminders

- `reminder_rules` define trigger type + offset (e.g., "appointment_upcoming, -1 day") and link to a `message_templates` row.
- Background worker (APScheduler or Celery beat) runs on a schedule (e.g., every 15 min), evaluates due reminders, and enqueues `messages` via Twilio/SendGrid integration clients.
- Templates support variable interpolation (`{{customer_name}}`, `{{appointment_date}}`) stored as JSONB variable list for admin UI validation.
- WhatsApp (Phase 3) added as an additional `channel` value once Business API access is provisioned — same `messages`/`message_templates` model, no schema change needed.

---

## 8. AI Assistant Features (Phase 2)

All AI calls are backend-only (service layer), logged to `ai_outputs` for traceability, and treated as **drafts requiring human review** before being sent or saved as official notes — the AI never sends a message or finalizes a note without an explicit user action.

- **Consultation Summary**: not built.
- **Follow-Up Recommendations**: not built.
- **Message Generation**: ✅ built. Real Anthropic Claude call, using customer context + upcoming appointment + existing `message_templates` as a style guide. Output logged to `ai_outputs` (type `message_draft`); 503 if `ANTHROPIC_API_KEY` isn't set, with no row persisted for a generation that never produced a draft.
- **Customer Risk Detection**: ✅ built, but as a **deterministic rules engine**, not a scheduled job or LLM call. The three flags it raises — overdue unresolved appointments, no inbound reply logged after outreach, and stalled leads (14+ days with nothing booked) — are all facts derivable directly from existing tables, so there was no need for either a background scheduler or generative AI to compute them. Results are read-model computed on request (`GET /ai/risk-flags`), not persisted to `ai_outputs` or a `risk_flag` row, since they're cheap to recompute and always reflect current state rather than a point-in-time snapshot.

---

## 9. Progress Tracking & Reporting (Phase 2)

- Progress Timeline: ✅ built. Read-model merging `photos` (before/simulation/result) and `appointments` into one chronologically-sorted view per customer (Pydantic discriminated union, not a dedicated table). `consultation_notes` are staff-only and intentionally excluded from this customer-visible view — see Progress Report below for where they do appear.
- Progress Report: ✅ built, but generated with **reportlab** rather than WeasyPrint — WeasyPrint needs native Cairo/Pango/GDK-Pixbuf libraries that are unreliable to install (especially on Windows); reportlab is pure Python with zero system dependencies. The PDF is generated synchronously and **returned directly to the requester** regardless of storage configuration (it doesn't need S3/R2 to do its primary job); saving a copy to `reports.pdf_storage_key` for later re-download via signed URL is best-effort and degrades gracefully when storage isn't configured. Includes consultation notes (staff-only content), so report access matches that same RBAC boundary, not the timeline's customer-visible one.

---

## 10. Business Intelligence Dashboard (Phase 2)

- Customer metrics (new leads, conversions, active, returning) — ✅ built. New leads = customers created in the date range; conversions = lead → consultation_scheduled transitions read from `audit_logs` (no dedicated `status_history` table was needed); active/returning = current `customers.status` counts. Admin-only.
- Appointment metrics (scheduled/completed/no-show rate) — ✅ built, from `appointments`, scoped to the same date range. No-show rate is computed only over *resolved* appointments (completed/no-show/cancelled) so still-pending ones don't skew it.
- Revenue by month/service/stylist — **not built**. Blocked on a `revenue_records` table and a "record revenue" workflow, neither of which exist yet.
- Retention metrics (maintenance compliance, repeat visits, CLV) — **not built**, same blocker as above (CLV specifically needs `revenue_records`).

---

## 11. Phased Delivery Plan

### Phase 1 — MVP (Foundation)
1. ✅ Project scaffolding: Next.js + FastAPI repos, Postgres + Alembic baseline. (CI and Clerk/Auth0 wiring not done — no CI pipeline configured yet, auth provider undecided.)
2. ✅ CRM: customer CRUD, status pipeline, role-scoped views.
3. ❌ Customer Portal: not built (backend RBAC for the `customer` role is fully wired/tested; no customer-facing frontend exists yet).
4. ✅ Photo Upload: before/simulation/result categories, presigned upload flow. (S3/R2 not provisioned — uploads return 503 until configured.)
5. ✅ Appointment Management: CRUD, Day/Week/Month calendar UI, status transitions.
6. 🟡 SMS + Email Reminders: manual send + templates built; Twilio/SendGrid not provisioned (503); automated reminder *dispatch job* not built.
7. ✅ Dashboard: exceeds the original "basic" scope — full customer + appointment metrics, not just counts.

**Exit criteria**: not yet met end-to-end — front desk/stylist workflows are fully wired, but there's no real login (auth provider undecided) and no automated reminder dispatch, so this can't run unattended yet.

### Phase 2 — Intelligence & Reporting
1. 🟡 AI Assistant: Message Generation ✅ and Customer Risk Detection ✅ (as a rules engine, not LLM) built; Consultation Summary and Follow-Up Recommendations not built.
2. ✅ Progress Reports with PDF export — via reportlab, not WeasyPrint (see §9).
3. 🟡 Business Analytics dashboard: Customer + Appointment metrics ✅; Revenue, Retention, CLV not built (blocked on `revenue_records`, see §10).
4. ❌ Admin-approved export workflow + audit trail completeness pass — not built (audit logging itself is in place and used throughout).

### Phase 3 — Scale & Expansion
1. Mobile app (React Native, reusing FastAPI backend).
2. WhatsApp Business API integration (extends `messages.channel`).
3. Advanced reporting (cohort analysis, multi-stylist performance comparisons).
4. Multi-location support (add `locations` table; scope customers/appointments/staff by location).

---

## 12. Cross-Cutting Engineering Standards

- **Migrations**: every schema change ships as an Alembic migration, reviewed alongside the model change, never edited after merge.
- **Testing**: pytest for backend (unit on services, integration on API + DB via test containers), Playwright/Vitest for frontend critical flows (login, photo upload, booking).
- **Responsive design**: Tailwind breakpoints tested at minimum for mobile (customer portal usage skews mobile), tablet (front desk), desktop (admin/stylist).
- **Error handling**: consistent Problem-Detail-style JSON error responses; no stack traces leaked to client.
- **Observability**: structured logging (request id, actor id, role) + error tracking (e.g., Sentry) from Phase 1, since this is a security/privacy-sensitive system.
- **Secrets management**: all provider keys (Twilio, SendGrid, S3/R2, Clerk/Auth0, AI provider) via environment variables / platform secret stores — never committed.

---

## 13. Open Questions for Stakeholder Confirmation

Still open:
- Auth provider: Clerk vs Auth0.
- Storage provider: S3 vs Cloudflare R2.
- Single clinic vs. multi-location from day one (affects `locations` schema timing).
- WhatsApp Business API account ownership/provisioning timeline (Phase 3 dependency).
- Whether billing/payments are in scope anywhere in this spec (none mentioned — revenue is tracked but no payment processor specified, and `revenue_records` itself isn't built yet either).
- Whether/when to build the customer-facing portal frontend.

Resolved during implementation (no further input needed):
- AI provider/model: Anthropic Claude (`claude-sonnet-4-6`), used for Message Generation.
- PDF generation library: reportlab, not WeasyPrint (system-dependency reliability, see §9).
- Customer Risk Detection: implemented as a rules engine, not an LLM call (see §8) — the AI provider choice above didn't end up mattering for this feature.
