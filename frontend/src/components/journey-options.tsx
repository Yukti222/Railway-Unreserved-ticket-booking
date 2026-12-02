import type { TrainClass } from "@/lib/api";

interface JourneyOptionsProps {
  passengerCount: number;
  trainClass: TrainClass;
  onPassengerCountChange: (count: number) => void;
  onTrainClassChange: (trainClass: TrainClass) => void;
}

const TRAIN_CLASSES: { value: TrainClass; label: string }[] = [
  { value: "ORDINARY", label: "Ordinary" },
  { value: "EXPRESS", label: "Express" },
  { value: "SUPERFAST", label: "Superfast" },
];

export function JourneyOptions({
  passengerCount,
  trainClass,
  onPassengerCountChange,
  onTrainClassChange,
}: JourneyOptionsProps) {
  return (
    <section className="grid gap-5 rounded-xl border border-border bg-white p-5 sm:grid-cols-2 sm:p-6">
      <div>
        <h2 className="text-sm font-semibold text-foreground">Passengers</h2>
        <div className="mt-3 inline-flex items-center rounded-lg border border-border">
          <button
            aria-label="Remove one passenger"
            className="h-10 w-10 rounded-l-lg text-lg font-semibold text-rail-blue hover:bg-slate-50 disabled:cursor-not-allowed disabled:text-slate-300"
            disabled={passengerCount <= 1}
            onClick={() => onPassengerCountChange(passengerCount - 1)}
            type="button"
          >
            −
          </button>
          <output
            aria-live="polite"
            className="min-w-12 text-center font-semibold tabular-nums text-foreground"
          >
            {passengerCount}
          </output>
          <button
            aria-label="Add one passenger"
            className="h-10 w-10 rounded-r-lg text-lg font-semibold text-rail-blue hover:bg-slate-50 disabled:cursor-not-allowed disabled:text-slate-300"
            disabled={passengerCount >= 4}
            onClick={() => onPassengerCountChange(passengerCount + 1)}
            type="button"
          >
            +
          </button>
        </div>
        <p className="mt-2 text-xs text-slate-500">Up to 4 passengers per booking</p>
      </div>

      <div>
        <label
          className="block text-sm font-semibold text-foreground"
          htmlFor="train-class"
        >
          Train category
        </label>
        <select
          className="mt-3 h-10 w-full rounded-lg border border-border bg-white px-3 text-sm text-foreground"
          id="train-class"
          onChange={(event) => onTrainClassChange(event.target.value as TrainClass)}
          value={trainClass}
        >
          {TRAIN_CLASSES.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
        <p className="mt-2 text-xs text-slate-500">
          Fare category used by the prototype tariff.
        </p>
      </div>
    </section>
  );
}
