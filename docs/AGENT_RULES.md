# AI Coding Agent Rules & Token-Efficiency Guardrails

1. **Mandatory Context Load:** Always read `AGENTS.md` and `docs/PROGRESS.md` first before touching any code.
2. **Small, Testable Steps:** Implement only one logical unit or endpoint per turn. Never dump unverified multi-file rewrites across unrelated modules.
3. **Train Service Availability Guard:** Do NOT issue a ticket if the selected train/corridor service is marked `CANCELLED`, `SUSPENDED`, or experiencing severe disruption (`HEAVY_DELAY_BLOCKED`). Validate service availability before confirming payment or signing the QR token.
4. **UI Theme & UX:** Use a clean, minimal, high-contrast light theme (white/slate backgrounds, emerald/amber/rose status badges). Never default to dark mode.
5. **State Machine Integrity:** Frontend must NEVER mark a ticket as `ISSUED`. Only the backend payment verification endpoint or webhook (after confirming service is not cancelled/blocked) may sign the JWT and set status to `ISSUED`.
6. **Security & Secrets:** Never commit `.env`, `*.db`, or `backend/keys/*.pem`. Always keep `.env.example` in sync when adding new environment variables.
7. **Known Scope Boundaries:** Keep offline verification on a single active keypair for this prototype, include fallback distance estimation when graph edges are sparse, and cover invalid webhook signatures, cancelled/disrupted train blocks, and expired/tampered tokens with automated tests.
8. **Mandatory Handoff Update:** After completing a task, update `docs/PROGRESS.md` (`Current Handoff State`, checkboxes, and `Handoff Log`).