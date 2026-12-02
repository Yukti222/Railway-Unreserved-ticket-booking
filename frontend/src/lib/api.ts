const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

let simulatedApiLatencyMs = 0;

export function setSimulatedApiLatency(delayMs: number): void {
  if (!Number.isFinite(delayMs) || delayMs < 0) {
    throw new RangeError("Simulated API latency must be a non-negative number.");
  }
  simulatedApiLatencyMs = delayMs;
}

async function applySimulatedApiLatency(): Promise<void> {
  const delayMs = simulatedApiLatencyMs;
  if (typeof window === "undefined" || delayMs === 0) {
    return;
  }
  await new Promise<void>((resolve) => {
    window.setTimeout(resolve, delayMs);
  });
}

export type TrainClass = "ORDINARY" | "EXPRESS" | "SUPERFAST";

export type ServiceStatus =
  | "ON_TIME"
  | "DELAYED"
  | "HEAVY_DELAY_BLOCKED"
  | "CANCELLED"
  | "SUSPENDED";

export type BookingStatus =
  | "INITIATED"
  | "PAYMENT_PENDING"
  | "ISSUED"
  | "BLOCKED"
  | "FAILED"
  | "REFUNDED";

export type DistanceStatus = "GRAPH" | "ESTIMATED_FALLBACK";

export interface Station {
  station_code: string;
  name: string;
  city: string;
  state: string;
  latitude: number;
  longitude: number;
}

export interface StationTrainBoardItem {
  train_number: string;
  name: string;
  stop_order: number;
  arrival_time: string | null;
  departure_time: string | null;
  day_offset: number;
  service_status: ServiceStatus;
  delay_minutes: number | null;
  status_source: string;
}

export interface FareBreakdown {
  base_fare_paise: number;
  convenience_fee_paise: number;
  total_fare_paise: number;
  tariff_mode: "PROTOTYPE_NO_GST";
  convenience_fee_label: string;
  is_prototype: true;
  gst_included: false;
  gst_label: "No GST applied";
}

export interface FareQuote {
  source_station_code: string;
  destination_station_code: string;
  distance_km: number;
  distance_status: DistanceStatus;
  passenger_count: number;
  train_category: TrainClass;
  fare_breakdown: FareBreakdown;
  train_number: string | null;
  booking_blocked: boolean;
  block_reason: string | null;
  service_status: ServiceStatus | null;
  delay_minutes: number | null;
  status_source: string | null;
}

export interface FareQuoteParams {
  source_station_code: string;
  destination_station_code: string;
  passenger_count?: number;
  train_category?: TrainClass;
  train_number?: string;
}

export interface BookingCreateRequest {
  idempotency_key: string;
  source_station_code: string;
  destination_station_code: string;
  train_number: string;
  passenger_count: number;
  train_class: TrainClass;
}

export interface PaymentConfirmationRequest {
  order_id: string;
  payment_id: string;
  signature: string;
}

export interface BookingResponse {
  booking_id: string;
  status: BookingStatus;
  source_station_code: string;
  destination_station_code: string;
  train_number: string | null;
  passenger_count: number;
  train_class: TrainClass;
  fare_amount_paise: number;
  payment_order_id: string | null;
  payment_id: string | null;
  ticket_token: string | null;
  issued_at: string | null;
  valid_from: string | null;
  valid_until: string | null;
  status_reason: string | null;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function getErrorMessage(payload: unknown, status: number): string {
  let detail = payload;
  if (
    typeof payload === "object" &&
    payload !== null &&
    "detail" in payload
  ) {
    detail = payload.detail;
  }

  if (typeof detail === "string" && detail.length > 0) {
    return detail;
  }
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item: unknown) => {
      if (typeof item === "string") {
        return [item];
      }
      if (
        typeof item === "object" &&
        item !== null &&
        "msg" in item &&
        typeof item.msg === "string"
      ) {
        return [item.msg];
      }
      return [];
    });
    if (messages.length > 0) {
      return messages.join("; ");
    }
  }

  return `API request failed with status ${status}.`;
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  await applySimulatedApiLatency();
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers,
  });
  const responseText = await response.text();
  let payload: unknown;

  if (responseText.length > 0) {
    try {
      payload = JSON.parse(responseText) as unknown;
    } catch (error) {
      if (!(error instanceof SyntaxError)) {
        throw error;
      }
      if (response.ok) {
        throw new ApiError(
          "API returned an invalid JSON response.",
          response.status,
        );
      }
      payload = responseText;
    }
  }

  if (!response.ok) {
    throw new ApiError(getErrorMessage(payload, response.status), response.status);
  }
  if (payload === undefined) {
    throw new ApiError("API returned an empty response.", response.status);
  }

  return payload as T;
}

export function searchStations(query: string, limit = 10): Promise<Station[]> {
  const normalizedQuery = query.trim();
  if (!normalizedQuery) {
    throw new Error("Station search query cannot be blank.");
  }

  const search = new URLSearchParams({
    q: normalizedQuery,
    limit: String(limit),
  });
  return requestJson<Station[]>(`/api/stations?${search.toString()}`);
}

export function getStationTrains(
  stationCode: string,
): Promise<StationTrainBoardItem[]> {
  return requestJson<StationTrainBoardItem[]>(
    `/api/stations/${encodeURIComponent(stationCode)}/trains`,
  );
}

export function getFareQuote(params: FareQuoteParams): Promise<FareQuote> {
  const search = new URLSearchParams();
  search.set("source_station_code", params.source_station_code);
  search.set("destination_station_code", params.destination_station_code);
  if (params.passenger_count !== undefined) {
    search.set("passenger_count", String(params.passenger_count));
  }
  if (params.train_category !== undefined) {
    search.set("train_category", params.train_category);
  }
  if (params.train_number !== undefined) {
    search.set("train_number", params.train_number);
  }

  return requestJson<FareQuote>(`/api/fare?${search.toString()}`);
}

export function createBooking(
  booking: BookingCreateRequest,
): Promise<BookingResponse> {
  return requestJson<BookingResponse>("/api/bookings", {
    method: "POST",
    body: JSON.stringify(booking),
  });
}

export function getBooking(bookingId: string): Promise<BookingResponse> {
  return requestJson<BookingResponse>(
    `/api/bookings/${encodeURIComponent(bookingId)}`,
  );
}

export function confirmBookingPayment(
  bookingId: string,
  payment: PaymentConfirmationRequest,
): Promise<BookingResponse> {
  return requestJson<BookingResponse>(
    `/api/bookings/${encodeURIComponent(bookingId)}/confirm-payment`,
    {
      method: "POST",
      body: JSON.stringify(payment),
    },
  );
}
