# RailSwift frontend

The Next.js App Router commuter screen supports station search, a source-station
train board, fare estimates, disruption checks, and simulated booking. The
top-bar network selector adds 800 ms for 3G or 2,000 ms for 2G to API requests.

The booking API owns payment confirmation and ticket issuance. In simulated
payment mode, a successful booking navigates to `/ticket/[id]`; that ticket
screen and the `/verify` scanner are separate, not-yet-built routes.

## Development

```bash
npm run dev
```

Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` when the backend is not
available at `http://localhost:8000`. Typed backend requests are in
`src/lib/api.ts`.

## Validation

```bash
npm run lint
npm run build
```
