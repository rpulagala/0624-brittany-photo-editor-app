# Hair Restoration & Wig Business Management Platform

Phase 1 is fully wired up, plus most of Phase 2's AI/reporting features. See `project-spec.txt` for requirements and `project-plan.md` for the full technical plan and current implementation status (`project-plan.md` §0).

## Structure

- `backend/` — FastAPI REST API, clean-architecture layered (`api` → `services` → `repositories` → `models`)
- `frontend/` — Next.js (App Router) + TypeScript + Tailwind CSS
- `docker-compose.yml` — local PostgreSQL for development

## What's built

- **CRM** — customer CRUD, status pipeline, role-scoped views
- **Photo Management** — presigned-upload flow, before/simulation/result categories
- **Appointment Management** — CRUD, status transitions, Day/Week/Month calendar
- **Consultation Notes** — stylist/admin-authored, staff-only
- **Messaging** — admin-managed templates, manual send (SMS/email)
- **Progress Timeline** — chronological photos + appointments per customer
- **Progress Reports** — PDF generation and download (reportlab)
- **BI Dashboard** — customer + appointment metrics (admin-only)
- **AI Message Generation** — real Anthropic Claude drafts for staff review
- **AI Customer Risk Detection** — rules-based (overdue appointments, no response, stalled leads)

100 backend tests (pytest), 23 frontend E2E tests (Playwright) — both passing.

## Backend setup

```
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements-dev.txt
copy .env.example .env         # then fill in provider keys
```

Start local Postgres:

```
docker compose up -d postgres
```

Run migrations and start the API:

```
alembic upgrade head
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

Run tests:

```
pytest
```

## Frontend setup

```
cd frontend
npm install
copy .env.local.example .env.local   # then fill in NEXT_PUBLIC_API_URL and auth keys
npm run dev
```

App: http://localhost:3000

Run E2E tests (Playwright — starts its own dev server automatically):

```
npm run test:e2e
```

## Seeding test data

With Postgres running and migrations applied:

```
cd backend
python -m scripts.seed_data
```

Inserts 5 users (one per role + admin), 5 customers across every status, appointments, photos, and message templates. Safe to re-run — clears existing rows first.

## Not yet wired up

Pending credentials/decisions called out in `project-plan.md` §0/§13:

- **Auth provider** (Clerk or Auth0) — `get_current_user` returns 501 without it; every RBAC rule in the app is implemented and tested by overriding this dependency directly, not via a real login flow. `backend/app/core/security.py`, `frontend/src/lib/auth.ts`
- **Storage** (S3 or Cloudflare R2) — photo/report storage calls return 503 until `backend/.env` has real credentials; primary actions (upload confirm, PDF download) still work since they don't depend on storage
- **Twilio / SendGrid / Anthropic API key** — message sending and AI drafting are fully wired but return 503 without real keys in `backend/.env`
- **Reminder dispatch job** — `backend/app/workers/reminder_scheduler.py` is stubbed, not scheduled
- **Revenue tracking** — no `revenue_records` table or "record revenue" workflow yet, so the Revenue and Retention (incl. CLV) dashboard sections are placeholders
- **AI Consultation Summary / Follow-Up Recommendations** — not built
- **Customer-facing portal** — `frontend/src/app/(customer)/portal` is still the original placeholder; no customer login/profile/timeline UI exists yet
- **Admin-approved export workflow** — not built
