"use client";

import { useEffect, useId, useRef, useState } from "react";

import { searchStations, type Station } from "@/lib/api";

interface StationAutocompleteProps {
  label: string;
  value: string;
  selectedStation: Station | null;
  onChange: (value: string, station: Station | null) => void;
}

interface SearchState {
  query: string;
  stations: Station[];
  loading: boolean;
  error: string | null;
}

function formatStation(station: Station): string {
  return `${station.name} (${station.station_code})`;
}

export function StationAutocomplete({
  label,
  value,
  selectedStation,
  onChange,
}: StationAutocompleteProps) {
  const inputId = useId();
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const searchSequence = useRef(0);
  const [searchState, setSearchState] = useState<SearchState>({
    query: "",
    stations: [],
    loading: false,
    error: null,
  });

  useEffect(
    () => () => {
      if (searchTimer.current !== null) {
        clearTimeout(searchTimer.current);
      }
      searchSequence.current += 1;
    },
    [],
  );

  function handleInputChange(nextValue: string) {
    onChange(nextValue, null);
    if (searchTimer.current !== null) {
      clearTimeout(searchTimer.current);
    }

    const sequence = ++searchSequence.current;
    const query = nextValue.trim();
    if (query.length < 2) {
      setSearchState({ query: nextValue, stations: [], loading: false, error: null });
      return;
    }

    setSearchState({ query: nextValue, stations: [], loading: true, error: null });
    searchTimer.current = setTimeout(() => {
      void searchStations(query, 8)
        .then((stations) => {
          if (sequence === searchSequence.current) {
            setSearchState({
              query: nextValue,
              stations,
              loading: false,
              error: null,
            });
          }
        })
        .catch((error: unknown) => {
          if (sequence === searchSequence.current) {
            setSearchState({
              query: nextValue,
              stations: [],
              loading: false,
              error:
                error instanceof Error
                  ? error.message
                  : "Station search failed. Please try again.",
            });
          }
        });
    }, 250);
  }

  function handleSelect(station: Station) {
    if (searchTimer.current !== null) {
      clearTimeout(searchTimer.current);
    }
    searchSequence.current += 1;
    setSearchState({ query: "", stations: [], loading: false, error: null });
    onChange(formatStation(station), station);
  }

  const showResults =
    selectedStation === null &&
    searchState.query === value &&
    value.trim().length >= 2;

  return (
    <div className="relative min-w-0 flex-1">
      <label
        className="mb-2 block text-sm font-semibold text-slate-700"
        htmlFor={inputId}
      >
        {label}
      </label>
      <input
        aria-autocomplete="list"
        aria-controls={`${inputId}-results`}
        aria-expanded={showResults}
        autoComplete="off"
        className="h-12 w-full rounded-lg border border-border bg-white px-3 text-base text-foreground placeholder:text-slate-400"
        id={inputId}
        onChange={(event) => handleInputChange(event.target.value)}
        placeholder="Search station name or code"
        role="combobox"
        value={value}
      />
      {showResults && (
        <div
          className="absolute z-20 mt-1 max-h-64 w-full overflow-y-auto rounded-lg border border-border bg-white shadow-lg"
          id={`${inputId}-results`}
          role="listbox"
        >
          {searchState.loading && (
            <p className="px-3 py-3 text-sm text-slate-600" role="status">
              Searching stations…
            </p>
          )}
          {searchState.error && (
            <p className="px-3 py-3 text-sm text-status-danger" role="alert">
              {searchState.error}
            </p>
          )}
          {!searchState.loading &&
            !searchState.error &&
            searchState.stations.length === 0 && (
              <p className="px-3 py-3 text-sm text-slate-600">
                No matching stations found.
              </p>
            )}
          {searchState.stations.map((station) => (
            <button
              aria-selected={false}
              className="block w-full border-b border-border px-3 py-3 text-left last:border-b-0 hover:bg-slate-50"
              key={station.station_code}
              onClick={() => handleSelect(station)}
              role="option"
              type="button"
            >
              <span className="block font-semibold text-foreground">
                {station.name}
                <span className="ml-2 font-mono text-sm text-rail-blue">
                  {station.station_code}
                </span>
              </span>
              <span className="mt-0.5 block text-sm text-slate-600">
                {station.city}, {station.state}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
