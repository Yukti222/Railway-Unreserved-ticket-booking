import type { FareQuote } from "@/lib/api";

interface FareReceiptCardProps {
  quote: FareQuote | null;
  loading: boolean;
  error: string | null;
}

const inr = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function formatPaise(amountPaise: number): string {
  return inr.format(amountPaise / 100);
}

export function FareReceiptCard({
  quote,
  loading,
  error,
}: FareReceiptCardProps) {
  return (
    <section
      aria-labelledby="fare-receipt-heading"
      className="rounded-xl border border-border bg-white p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2
            className="text-lg font-semibold text-foreground"
            id="fare-receipt-heading"
          >
            Fare receipt
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Transparent estimate before you book
          </p>
        </div>
        <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-rail-blue">
          Prototype Tariff — No GST
        </span>
      </div>

      {loading && (
        <p className="mt-5 text-sm text-slate-600" role="status">
          Calculating fare…
        </p>
      )}
      {error && (
        <p className="mt-5 text-sm text-status-danger" role="alert">
          {error}
        </p>
      )}
      {!loading && !error && !quote && (
        <p className="mt-5 rounded-lg bg-slate-50 px-4 py-5 text-sm text-slate-600">
          Choose both stations to calculate a fare.
        </p>
      )}
      {!loading && !error && quote && (
        <>
          <div className="mt-5 flex flex-wrap justify-between gap-2 border-b border-border pb-4 text-sm">
            <span className="text-slate-600">
              {quote.distance_km.toFixed(1)} km ·{" "}
              {quote.distance_status === "GRAPH"
                ? "Rail graph route"
                : "Estimated route"}
            </span>
            <span className="font-medium text-foreground">
              {quote.passenger_count}{" "}
              {quote.passenger_count === 1 ? "passenger" : "passengers"}
            </span>
          </div>
          <dl className="space-y-3 py-4 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-slate-600">Base fare</dt>
              <dd className="font-medium tabular-nums text-foreground">
                {formatPaise(quote.fare_breakdown.base_fare_paise)}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-slate-600">
                Prototype convenience fee · ₹5 × {quote.passenger_count}
              </dt>
              <dd className="font-medium tabular-nums text-foreground">
                {formatPaise(quote.fare_breakdown.convenience_fee_paise)}
              </dd>
            </div>
          </dl>
          <div className="flex items-baseline justify-between border-t border-border pt-4">
            <span className="font-semibold text-foreground">Total</span>
            <span className="text-xl font-bold tabular-nums text-foreground">
              {formatPaise(quote.fare_breakdown.total_fare_paise)}
            </span>
          </div>
        </>
      )}
    </section>
  );
}
