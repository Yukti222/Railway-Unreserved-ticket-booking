# Project Specification: RailSwift (Fault-Tolerant Unreserved Railway Ticketing System)

## 1. Overview
RailSwift is a CV-ready, offline-first unreserved (general) railway ticketing system engineered to fix the core failures of Indian Railways' UTS app: strict GPS geofencing blocks inside stations, network timeouts in crowded terminals, duplicate UPI charges, ticket screenshot sharing, and blind ticket issuance during train cancellations or severe disruptions.

## 2. Core User Flows
1. **Commuter Booking (`/`)**:
   - Searches source and destination stations across a connected all-India railway graph with shortest-path distance and fare calculation.
   - Checks active train/corridor service availability (`ON_TIME`, `DELAYED`, `HEAVY_DELAY_BLOCKED`, `CANCELLED`, `SUSPENDED`) before allowing payment or ticket issuance.
   - Selects passenger count (1–4) and train class (`ORDINARY`, `EXPRESS`, `SUPERFAST`).
   - Completes payment via Razorpay Test Mode or built-in **Simulated UPI Mode** (`SIMULATE_PAYMENTS=true`), protected by client-generated idempotency keys.
   - Displays an active digital ticket (`/ticket/[id]`) with delayed activation countdown, live clock, and rotating 15-second TOTP visual anti-screenshot watermark.
2. **Offline TTE Verifier (`/verify`)**:
   - Scans ticket QR codes via device camera **without internet access**.
   - Verifies asymmetric cryptographic signature (`RS256` / `Ed25519`), activation window (`nbf`), and expiry (`exp`) using a bundled public key and ±120s clock-skew tolerance.
   - Outputs clear verification states: `VALID`, `NOT_YET_ACTIVE`, `EXPIRED`, or `TAMPERED`.
3. **Demo / Interview Network & Disruption Simulator**:
   - Includes UI/admin toggles to simulate **2G/3G high latency (2000ms delay)** and **train cancellation / heavy-delay blocks** during technical interviews.

## 3. Domain & Anti-Fraud Rules
- **Service Availability & Cancellation Guard:** Tickets MUST NOT be initiated or issued if the selected train/corridor is marked `CANCELLED`, `SUSPENDED`, or `HEAVY_DELAY_BLOCKED`. If a disruption occurs between order creation and payment confirmation, the booking transitions to `REFUNDED` / `BLOCKED` without signing a QR token.
- **Time-Locked Activation:** Tickets become valid **3 minutes after issuance** (`valid_from = issued_at + 180s`) instead of relying on broken station GPS geofencing. This prevents last-second booking upon spotting a TTE.
- **Validity Window:** Tickets expire **3 hours** after `valid_from` (`valid_until = valid_from + 10800s`).
- **Screenshot Prevention:** Live ticket UI renders a real-time ticking clock and a deterministic 15-second rotating visual hash/badge derived from the ticket ID.
- **Idempotency Guarantee:** Re-submitting a booking with the same `idempotency_key` never creates duplicate orders or double charges; it returns the current state of the existing booking.