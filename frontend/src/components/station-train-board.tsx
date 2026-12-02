import type { StationTrainBoardItem } from "@/lib/api";
import { ServiceStatusBadge } from "@/components/service-status-badge";

interface StationTrainBoardProps {
  stationName: string | null;
  trains: StationTrainBoardItem[];
  selectedTrainNumber: string | null;
  loading: boolean;
  error: string | null;
  onSelect: (train: StationTrainBoardItem) => void;
}

function displayTime(train: StationTrainBoardItem): string {
  const time = train.departure_time ?? train.arrival_time;
  return time ? time.slice(0, 5) : "—";
}

export function StationTrainBoard({
  stationName,
  trains,
  selectedTrainNumber,
  loading,
  error,
  onSelect,
}: StationTrainBoardProps) {
  return (
    <section
      aria-labelledby="train-board-heading"
      className="rounded-xl border border-border bg-white p-5 sm:p-6"
    >
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
        <h2
          className="text-lg font-semibold text-foreground"
          id="train-board-heading"
        >
          Station train board
        </h2>
        <p className="text-sm text-slate-600">
          {stationName ? `Trains stopping at ${stationName}` : "Choose a source station"}
        </p>
      </div>

      {!stationName && (
        <p className="rounded-lg bg-slate-50 px-4 py-5 text-sm text-slate-600">
          Select a source station to see its train board.
        </p>
      )}
      {stationName && loading && (
        <p className="rounded-lg bg-slate-50 px-4 py-5 text-sm text-slate-600" role="status">
          Loading train services…
        </p>
      )}
      {stationName && error && (
        <p className="rounded-lg bg-status-danger-surface px-4 py-5 text-sm text-status-danger" role="alert">
          {error}
        </p>
      )}
      {stationName && !loading && !error && trains.length === 0 && (
        <p className="rounded-lg bg-slate-50 px-4 py-5 text-sm text-slate-600">
          No scheduled trains are listed for this station.
        </p>
      )}
      {stationName && !loading && !error && trains.length > 0 && (
        <div className="space-y-2">
          {trains.map((train) => {
            const isSelected = selectedTrainNumber === train.train_number;
            return (
              <button
                aria-pressed={isSelected}
                className={`flex w-full flex-wrap items-center justify-between gap-3 rounded-lg border p-3 text-left ${
                  isSelected
                    ? "border-rail-blue bg-blue-50"
                    : "border-border bg-white hover:bg-slate-50"
                }`}
                key={train.train_number}
                onClick={() => onSelect(train)}
                type="button"
              >
                <span className="min-w-[7rem]">
                  <span className="block font-mono text-sm font-semibold tabular-nums text-foreground">
                    {train.train_number}
                  </span>
                  <span className="mt-0.5 block text-sm text-slate-600">
                    {train.name}
                  </span>
                </span>
                <span className="text-sm font-semibold tabular-nums text-foreground">
                  {displayTime(train)}
                </span>
                <ServiceStatusBadge
                  delayMinutes={train.delay_minutes}
                  status={train.service_status}
                />
              </button>
            );
          })}
        </div>
      )}
      <p className="mt-3 text-xs text-slate-500">
        Select a train to include its service status in the booking check.
      </p>
    </section>
  );
}
