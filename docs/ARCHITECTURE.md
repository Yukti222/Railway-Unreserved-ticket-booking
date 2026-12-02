# System Architecture & Technical Design

## 1. Tech Stack
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS (Clean, high-contrast light UI optimized for low-bandwidth loading).
- **Backend:** FastAPI (Python 3.11+), SQLAlchemy ORM, Pydantic v2.
- **Database:** SQLite (`railswift.db`) with indexed columns for fast station search, stoppages, and train lookups across all-India railway stations, schema-compatible with PostgreSQL.
- **Cryptography:** Asymmetric `RS256` (2048-bit RSA) or `Ed25519` keypair (`PyJWT` / `cryptography` on backend, `jose` on frontend) for offline QR verification.
- **Payments:** Razorpay Test SDK + Idempotent Webhook + `SIMULATE_PAYMENTS` fallback mode.
- **Live Train Status:** Pluggable adapter (`live_train_provider.py`) with TTL caching and `SIMULATE_LIVE_TRAINS` fallback to `train_services` when external API keys or network access are unavailable.

## 2. Target Folder Structure
```text
railswift/
├── AGENTS.md
├── CLAUDE.md
├── .cursorrules
├── .clinerules
├── .env.example
├── .github/
│   └── copilot-instructions.md
├── docs/
│   ├── PROJECT_SPEC.md
│   ├── ARCHITECTURE.md
│   ├── AGENT_RULES.md
│   └── PROGRESS.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── seed.py
│   │   ├── data/
│   │   │   ├── stations_india.json
│   │   │   ├── station_edges_india.json
│   │   │   └── train_schedules_india.json
│   │   ├── services/
│   │   │   ├── graph_fare_engine.py
│   │   │   ├── live_train_provider.py
│   │   │   ├── service_guard.py
│   │   │   ├── crypto_signer.py
│   │   │   └── payment_service.py
│   │   └── routes/
│   │       ├── stations.py
│   │       ├── bookings.py
│   │       └── webhooks.py
│   ├── scripts/
│   │   └── generate_keys.py
│   ├── keys/                  # private.pem & public.pem (gitignored)
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── app/
    │   │   ├── page.tsx       # Commuter Booking Flow
    │   │   ├── ticket/[id]/   # Live Active Ticket View
    │   │   └── verify/        # Offline TTE QR Scanner
    │   ├── components/
    │   └── lib/
    │       ├── api.ts
    │       └── public_key.ts  # Bundled public key for offline verification
    └── package.json