# Project Build Progress & Cross-Agent Handoff

## Current Handoff State (READ THIS FIRST)
- **Active Phase:** Phase 3 — Commuter Frontend & Anti-Screenshot Ticket UI
- **Last Completed:** Built the commuter booking screen with station autocomplete, a live-status train board, passenger/category controls, fare receipt, disruption blocking, 2G/3G API latency simulation, and idempotent simulated booking submission. The UI follows backend-issued booking status and navigates to `/ticket/[id]`; that route remains unbuilt.
- **Files Created So Far:** `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `.clinerules`, `.github/copilot-instructions.md`, `.env.example`, `.env`, `.gitignore`, `backend/requirements.txt`, `backend/scripts/generate_keys.py`, `backend/keys/private.pem`, `backend/keys/public.pem`, `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/database.py`, `backend/app/main.py`, `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/seed.py`, `backend/app/data/stations_india.json`, `backend/app/data/station_edges_india.json`, `backend/app/data/train_schedules_india.json`, `backend/app/services/__init__.py`, `backend/app/services/graph_fare_engine.py`, `backend/app/services/live_train_provider.py`, `backend/app/services/service_guard.py`, `backend/app/services/crypto_signer.py`, `backend/app/services/payment_service.py`, `backend/app/routes/__init__.py`, `backend/app/routes/stations.py`, `backend/app/routes/bookings.py`, `backend/app/routes/webhooks.py`, `frontend/.gitignore`, `frontend/AGENTS.md`, `frontend/eslint.config.mjs`, `frontend/next-env.d.ts`, `frontend/next.config.ts`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/README.md`, `frontend/tsconfig.json`, `frontend/src/app/globals.css`, `frontend/src/app/layout.tsx`, `frontend/src/app/page.tsx`, `frontend/src/components/booking-screen.tsx`, `frontend/src/components/fare-receipt-card.tsx`, `frontend/src/components/journey-options.tsx`, `frontend/src/components/network-toggle.tsx`, `frontend/src/components/service-status-badge.tsx`, `frontend/src/components/station-autocomplete.tsx`, `frontend/src/components/station-train-board.tsx`, `frontend/src/lib/api.ts`, `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/AGENT_RULES.md`, `docs/PROGRESS.md`.
- **Immediate Next Step:** Build the active ticket screen at `/ticket/[id]`; do not implement `/verify` until the offline verifier phase.

---

## Phase 1: Foundation & Setup
- [x] Create root `.gitignore` excluding `.env`, `*.db`, `backend/keys/*.pem`, `node_modules/`, and `__pycache__/`
- [x] Initialize FastAPI backend (`backend/requirements.txt`, `config.py`, `database.py`, `main.py`)
- [x] Create `backend/scripts/generate_keys.py` and generate asymmetric keypair (`private.pem` & `public.pem`)
- [x] Create SQLAlchemy models (`stations`, `station_edges`, `train_services`, `train_stops`, `bookings`) and seed script (`backend/app/seed.py`) with `stations_india.json`, `station_edges_india.json`, and `train_schedules_india.json`

## Phase 2: Graph Fare Engine, Live Status & Disruption Guard, and Idempotent Booking API
- [x] Implement Dijkstra shortest-path + coordinate fallback fare calculator (`backend/app/services/graph_fare_engine.py`)
- [x] Implement cached live train status adapter (`backend/app/services/live_train_provider.py`) and train cancellation / heavy-delay issuance guard (`backend/app/services/service_guard.py`)
- [x] Build `GET /api/stations` (indexed search + limit), `GET /api/stations/{code}/trains`, and `GET /api/fare` endpoints
- [x] Build `POST /api/bookings` with `idempotency_key` deduplication and state machine (`INITIATED`, `PAYMENT_PENDING`, `ISSUED`, `BLOCKED`, `FAILED`, `REFUNDED`)
- [x] Implement payment confirmation (`SIMULATE_PAYMENTS` + Razorpay Test verification/webhook) & JWT QR signing (`crypto_signer.py`)

## Phase 3: Commuter Frontend & Anti-Screenshot Ticket UI
- [x] Initialize Next.js TypeScript + Tailwind CSS frontend (`frontend/`) with clean light theme and typed API client (`frontend/src/lib/api.ts`)
- [x] Build Commuter Booking Screen (`/`) with station search, station trains view, live fare preview, train status guard display, and 2G/3G latency simulator toggle
- [ ] Build Active Ticket Screen (`/ticket/[id]`) with QR code, 3-minute activation countdown, live clock, and 15s rotating TOTP watermark

## Phase 4: Offline TTE Verifier & CV Polish
- [ ] Sync `public.pem` to `frontend/src/lib/public_key.ts`
- [ ] Build Offline TTE QR Scanner (`/verify`) using `jose` with ±120s clock-skew tolerance
- [ ] Add `pytest` tests for idempotency, Dijkstra fare math, cancelled/delayed train ticket block, invalid webhook rejection, and expired/tampered token checks
- [ ] Write portfolio-grade `README.md` with system architecture flow and known trade-offs for GitHub and CV

## Handoff Log
- *2026-11-28:* Initialized cross-agent markdown instructions and v2 graph-based architecture docs.
- *2026-11-28:* Simplified tool pointer files to single-line references and added explicit testing & trade-off rules.
- *2026-11-28:* Added all-India station scale/fallback handling and train cancellation/heavy-delay issuance guard across specification and architecture docs.
- *2026-11-28:* Created the root `.gitignore` for environment secrets, databases, PEM keys, dependencies, and Python caches.
- *2026-11-28:* Added pinned backend dependencies and a 2048-bit RSA key-generation script.
- *2026-11-28:* Updated the pinned SQLAlchemy/Pydantic versions for Python 3.14 compatibility and generated `backend/keys/private.pem` plus `backend/keys/public.pem`.
- *2026-11-28:* Copied `.env.example` to gitignored `.env` and initialized the FastAPI app, database setup, localhost:3000 CORS, and `/health` endpoint.
- *2026-11-28:* Updated `.env.example`, `docs/ARCHITECTURE.md`, and `docs/PROGRESS.md` with `train_stops`, `train_schedules_india.json`, and `live_train_provider.py` caching/fallback rules.
- *2026-11-28:* Added indexed SQLAlchemy models, synthetic starter Indian station/route/train schedule data, and an idempotent seeder that populates only empty tables.
- *2026-11-28:* Added undirected Dijkstra routing, deterministic estimated-distance fallback, and prototype ₹5-minimum/₹5-rounding fare calculation in paise (ordinary 50 paise/km; express and superfast 60 paise/km; ₹15 superfast surcharge).
- *2026-11-28:* Added TTL-cached live status lookups with local DB fallback, an explicit API URL setting, and fail-closed service booking guard for blocked statuses or delays of 120+ minutes.
- *2026-11-28:* Added station search, live train board, and prototype fare quote endpoints with Pydantic v2 schemas, mounted under `/api`.
- *2026-11-28:* Added RS256 ticket signing, payment services, booking/idempotency and payment-confirmation routes, signed Razorpay webhooks, and booking response fields for payment/status reasons.
- *2026-11-28:* Initialized `frontend/` with Next.js App Router, TypeScript, and Tailwind CSS; created `frontend/src/app/globals.css`, `frontend/src/app/layout.tsx`, `frontend/src/app/page.tsx`, `frontend/src/lib/api.ts`, and `frontend/README.md`; generated package/config files; removed unused starter branding assets; and verified `npm run lint` and `npm run build`.
- *2026-11-28:* Built the commuter booking screen in `frontend/src/app/page.tsx` and `frontend/src/components/booking-screen.tsx`, `fare-receipt-card.tsx`, `journey-options.tsx`, `network-toggle.tsx`, `service-status-badge.tsx`, `station-autocomplete.tsx`, and `station-train-board.tsx`; added 3G/2G API delays in `frontend/src/lib/api.ts`; documented the screen in `frontend/README.md`; verified lint/build and browser-to-API simulated issuance (backend returned `ISSUED`, then UI navigated to the intentionally unbuilt `/ticket/[id]`).