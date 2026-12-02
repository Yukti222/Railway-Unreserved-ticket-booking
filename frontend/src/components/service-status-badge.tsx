import type { ServiceStatus } from "@/lib/api";

interface ServiceStatusBadgeProps {
  status: ServiceStatus;
  delayMinutes: number | null;
}

const STATUS_LABELS: Record<ServiceStatus, string> = {
  ON_TIME: "On time",
  DELAYED: "Delayed",
  HEAVY_DELAY_BLOCKED: "Heavy delay · blocked",
  CANCELLED: "Cancelled",
  SUSPENDED: "Suspended",
};

export function ServiceStatusBadge({
  status,
  delayMinutes,
}: ServiceStatusBadgeProps) {
  const isBlocked =
    status === "CANCELLED" ||
    status === "SUSPENDED" ||
    status === "HEAVY_DELAY_BLOCKED" ||
    (delayMinutes !== null && delayMinutes >= 120);
  const tone = isBlocked
    ? "bg-status-danger-surface text-status-danger"
    : status === "DELAYED"
      ? "bg-status-warning-surface text-status-warning"
      : "bg-status-success-surface text-status-success";
  const delayLabel =
    status === "DELAYED" && delayMinutes !== null
      ? ` · ${delayMinutes} min`
      : "";

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ${tone}`}
    >
      {STATUS_LABELS[status]}
      {delayLabel}
    </span>
  );
}
