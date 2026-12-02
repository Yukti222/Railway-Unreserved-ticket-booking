"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { FareReceiptCard } from "@/components/fare-receipt-card";
import { JourneyOptions } from "@/components/journey-options";
import { NetworkToggle, type NetworkMode } from "@/components/network-toggle";
import { StationAutocomplete } from "@/components/station-autocomplete";
import { StationTrainBoard } from "@/components/station-train-board";
import {
  createBooking,
  getFareQuote,
  getStationTrains,
  setSimulatedApiLatency,
  type FareQuote,
  type Station,
  type StationTrainBoardItem,
  type TrainClass,
} from "@/lib/api";

interface TrainBoardState {
  stationCode: string;
  trains: StationTrainBoardItem[];
  error: string | null;
}

interface FareState {
  key: string;
  quote: FareQuote | null;
  error: string | null;
}

const NETWORK_DELAY_MS: Record<NetworkMode, number> = {
  normal: 0,
  "3g": 800,
  "2g": 2000,
};

function getTrainBlockReason(train: StationTrainBoardItem): string | null {
  if (train.delay_minutes !== null && train.delay_minutes >= 120) {
    return `Booking is disabled because this train is delayed by ${train.delay_minutes} minutes.`;
  }
  switch (train.service_status) {
    case "CANCELLED":
      return "Booking is disabled because this train is cancelled.";
    case "SUSPENDED":
      return "Booking is disabled because this train service is suspended.";
    case "HEAVY_DELAY_BLOCKED":
      return "Booking is disabled because this train has a severe delay.";
    default:
      return null;
  }
}

function createIdempotencyKey(): string {
  if (typeof crypto === "undefined" || typeof crypto.randomUUID !== "function") {
    throw new Error("Secure booking keys are unavailable in this browser.");
  }
  return crypto.randomUUID();
}

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "The request failed. Please try again.";
}

export function BookingScreen() {
  const router = useRouter();
  const [networkMode, setNetworkMode] = useState<NetworkMode>("normal");
  const [sourceInput, setSourceInput] = useState("");
  const [destinationInput, setDestinationInput] = useState("");
  const [sourceStation, setSourceStation] = useState<Station | null>(null);
  const [destinationStation, setDestinationStation] = useState<Station | null>(
    null,
  );
  const [passengerCount, setPassengerCount] = useState(1);
  const [trainClass, setTrainClass] = useState<TrainClass>("ORDINARY");
  const [selectedTrain, setSelectedTrain] =
    useState<StationTrainBoardItem | null>(null);
  const [trainBoardState, setTrainBoardState] =
    useState<TrainBoardState | null>(null);
  const [fareState, setFareState] = useState<FareState | null>(null);
  const [bookingError, setBookingError] = useState<string | null>(null);
  const [bookingLoading, setBookingLoading] = useState(false);
  const idempotencyKey = useRef<string | null>(null);
  const submitting = useRef(false);

  const sourceCode = sourceStation?.station_code ?? null;
  const destinationCode = destinationStation?.station_code ?? null;
  const selectedTrainNumber = selectedTrain?.train_number ?? null;
  const fareKey = JSON.stringify([
    sourceCode,
    destinationCode,
    passengerCount,
    trainClass,
    selectedTrainNumber,
  ]);
  const hasDistinctStations =
    sourceStation !== null &&
    destinationStation !== null &&
    sourceStation.station_code !== destinationStation.station_code;
  const currentFareState = fareState?.key === fareKey ? fareState : null;
  const fareLoading = hasDistinctStations && currentFareState === null;
  const fareQuote = currentFareState?.quote ?? null;
  const fareError = currentFareState?.error ?? null;

  const currentTrainBoard =
    trainBoardState?.stationCode === sourceCode ? trainBoardState : null;
  const trainsLoading = sourceCode !== null && currentTrainBoard === null;
  const trains = currentTrainBoard?.trains ?? [];
  const trainsError = currentTrainBoard?.error ?? null;

  const trainBlockReason = selectedTrain
    ? getTrainBlockReason(selectedTrain)
    : null;
  const blockReason =
    trainBlockReason ??
    (fareQuote?.booking_blocked
      ? fareQuote.block_reason ?? "The selected train is currently blocked."
      : null);
  const bookingBlocked = blockReason !== null;
  const canBook =
    hasDistinctStations &&
    selectedTrain !== null &&
    fareQuote !== null &&
    !fareLoading &&
    !bookingBlocked &&
    !bookingLoading;

  useEffect(() => {
    if (!sourceCode) {
      return;
    }
    let active = true;
    getStationTrains(sourceCode)
      .then((items) => {
        if (active) {
          setTrainBoardState({
            stationCode: sourceCode,
            trains: items,
            error: null,
          });
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setTrainBoardState({
            stationCode: sourceCode,
            trains: [],
            error: errorMessage(error),
          });
        }
      });
    return () => {
      active = false;
    };
  }, [sourceCode]);

  useEffect(() => {
    if (!hasDistinctStations || !sourceCode || !destinationCode) {
      return;
    }
    let active = true;
    const key = fareKey;
    const timer = window.setTimeout(() => {
      getFareQuote({
        source_station_code: sourceCode,
        destination_station_code: destinationCode,
        passenger_count: passengerCount,
        train_category: trainClass,
        train_number: selectedTrainNumber ?? undefined,
      })
        .then((quote) => {
          if (active) {
            setFareState({ key, quote, error: null });
          }
        })
        .catch((error: unknown) => {
          if (active) {
            setFareState({ key, quote: null, error: errorMessage(error) });
          }
        });
    }, 200);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [
    destinationCode,
    fareKey,
    hasDistinctStations,
    passengerCount,
    selectedTrainNumber,
    sourceCode,
    trainClass,
  ]);

  useEffect(() => {
    idempotencyKey.current = null;
  }, [
    destinationCode,
    passengerCount,
    selectedTrainNumber,
    sourceCode,
    trainClass,
  ]);

  function handleNetworkChange(mode: NetworkMode) {
    setNetworkMode(mode);
    setSimulatedApiLatency(NETWORK_DELAY_MS[mode]);
  }

  function handleSourceChange(value: string, station: Station | null) {
    setSourceInput(value);
    setSourceStation(station);
    setSelectedTrain(null);
    setBookingError(null);
  }

  function handleDestinationChange(value: string, station: Station | null) {
    setDestinationInput(value);
    setDestinationStation(station);
    setBookingError(null);
  }

  function handleSwapStations() {
    setSourceInput(destinationInput);
    setDestinationInput(sourceInput);
    setSourceStation(destinationStation);
    setDestinationStation(sourceStation);
    setSelectedTrain(null);
    setBookingError(null);
  }

  function handlePassengerCountChange(count: number) {
    setPassengerCount(count);
    setBookingError(null);
  }

  function handleTrainClassChange(value: TrainClass) {
    setTrainClass(value);
    setBookingError(null);
  }

  function handleTrainSelect(train: StationTrainBoardItem) {
    setSelectedTrain(train);
    setBookingError(null);
  }

  async function handleBooking() {
    if (
      !canBook ||
      !sourceStation ||
      !destinationStation ||
      !selectedTrain ||
      submitting.current
    ) {
      return;
    }

    submitting.current = true;
    setBookingLoading(true);
    setBookingError(null);
    try {
      const requestKey = idempotencyKey.current ?? createIdempotencyKey();
      idempotencyKey.current = requestKey;
      const booking = await createBooking({
        idempotency_key: requestKey,
        source_station_code: sourceStation.station_code,
        destination_station_code: destinationStation.station_code,
        train_number: selectedTrain.train_number,
        passenger_count: passengerCount,
        train_class: trainClass,
      });

      if (booking.status === "BLOCKED") {
        setBookingError(
          booking.status_reason ?? "The service is blocked; no ticket was issued.",
        );
        return;
      }
      if (booking.status !== "ISSUED" || !booking.ticket_token) {
        setBookingError(
          booking.status_reason ??
            "Payment is not complete. The backend has not issued a ticket.",
        );
        return;
      }
      router.push(`/ticket/${encodeURIComponent(booking.booking_id)}`);
    } catch (error) {
      setBookingError(errorMessage(error));
    } finally {
      submitting.current = false;
      setBookingLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto max-w-6xl px-4 pb-12 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-4 border-b border-border py-4 sm:flex-row sm:items-center sm:justify-between">
          <Link
            className="text-xl font-bold tracking-tight text-rail-blue"
            href="/"
          >
            RailSwift
          </Link>
          <NetworkToggle mode={networkMode} onChange={handleNetworkChange} />
        </header>

        <div className="mx-auto max-w-4xl">
          <section className="py-8 sm:py-10">
            <p className="text-sm font-semibold tracking-wide text-rail-blue">
              UNRESERVED RAIL TRAVEL
            </p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
              Plan your journey
            </h1>
            <p className="mt-2 text-slate-600">
              Check trains and see a clear fare before you book.
            </p>
          </section>

          <section
            aria-labelledby="journey-heading"
            className="rounded-xl border border-border bg-white p-5 sm:p-6"
          >
            <h2
              className="mb-5 text-lg font-semibold text-foreground"
              id="journey-heading"
            >
              Your journey
            </h2>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
              <StationAutocomplete
                label="From"
                onChange={handleSourceChange}
                selectedStation={sourceStation}
                value={sourceInput}
              />
              <button
                aria-label="Swap source and destination stations"
                className="h-10 shrink-0 self-center rounded-lg border border-border px-3 text-sm font-semibold text-rail-blue hover:bg-slate-50 sm:mb-1"
                onClick={handleSwapStations}
                type="button"
              >
                Swap
              </button>
              <StationAutocomplete
                label="To"
                onChange={handleDestinationChange}
                selectedStation={destinationStation}
                value={destinationInput}
              />
            </div>
            {sourceStation &&
              destinationStation &&
              sourceStation.station_code === destinationStation.station_code && (
                <p className="mt-3 text-sm text-status-danger" role="alert">
                  Choose two different stations for your journey.
                </p>
              )}
          </section>

          <div className="mt-5">
            <StationTrainBoard
              error={trainsError}
              loading={trainsLoading}
              onSelect={handleTrainSelect}
              selectedTrainNumber={selectedTrainNumber}
              stationName={sourceStation?.name ?? null}
              trains={trains}
            />
          </div>

          <div className="mt-5">
            <JourneyOptions
              onPassengerCountChange={handlePassengerCountChange}
              onTrainClassChange={handleTrainClassChange}
              passengerCount={passengerCount}
              trainClass={trainClass}
            />
          </div>

          <div className="mt-5">
            <FareReceiptCard
              error={fareError}
              loading={fareLoading}
              quote={fareQuote}
            />
          </div>

          {selectedTrain && bookingBlocked && (
            <div
              className="mt-5 rounded-xl border border-red-200 bg-status-danger-surface p-4 text-sm text-status-danger"
              role="alert"
            >
              <p className="font-semibold">Booking unavailable</p>
              <p className="mt-1">{blockReason}</p>
            </div>
          )}
          {bookingError && (
            <div
              className="mt-5 rounded-xl border border-red-200 bg-status-danger-surface p-4 text-sm text-status-danger"
              role="alert"
            >
              {bookingError}
            </div>
          )}

          <div className="mt-6 flex flex-col items-stretch gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-5 text-slate-500">
              Simulated UPI · No real payment is collected.
            </p>
            <button
              className="min-h-12 rounded-lg bg-rail-blue px-6 py-3 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-300"
              disabled={!canBook}
              onClick={handleBooking}
              type="button"
            >
              {bookingLoading ? "Processing booking…" : "Pay & Issue Ticket"}
            </button>
          </div>
          <p aria-live="polite" className="sr-only">
            {bookingLoading ? "Booking is being processed." : ""}
          </p>
        </div>
      </div>
    </main>
  );
}
