import Link from "next/link";

export type NetworkMode = "normal" | "3g" | "2g";

interface NetworkToggleProps {
  mode: NetworkMode;
  onChange: (mode: NetworkMode) => void;
}

const NETWORK_OPTIONS: { mode: NetworkMode; label: string }[] = [
  { mode: "normal", label: "Normal" },
  { mode: "3g", label: "3G" },
  { mode: "2g", label: "2G" },
];

export function NetworkToggle({ mode, onChange }: NetworkToggleProps) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <div
        aria-label="Simulated network speed"
        className="inline-flex rounded-lg border border-border bg-surface p-1"
        role="group"
      >
        {NETWORK_OPTIONS.map((option) => (
          <button
            aria-pressed={mode === option.mode}
            className={`rounded-md px-2.5 py-1.5 text-xs font-semibold ${
              mode === option.mode
                ? "bg-rail-blue text-white"
                : "text-slate-600 hover:bg-slate-100"
            }`}
            key={option.mode}
            onClick={() => onChange(option.mode)}
            type="button"
          >
            {option.label}
          </button>
        ))}
      </div>
      <span aria-live="polite" className="text-xs text-slate-600">
        {mode === "normal"
          ? "Network: normal"
          : `Network: ${mode.toUpperCase()} · ${
              mode === "2g" ? "2,000" : "800"
            } ms added per request`}
      </span>
      <Link
        className="text-sm font-semibold text-rail-blue underline-offset-4 hover:underline"
        href="/verify"
        prefetch={false}
      >
        Verify ticket
      </Link>
    </div>
  );
}
