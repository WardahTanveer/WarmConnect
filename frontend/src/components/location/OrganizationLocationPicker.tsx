"use client";

import { useState } from "react";
import dynamic from "next/dynamic";
import { Search, MapPin, Loader2 } from "lucide-react";

const LocationPickerMap = dynamic(
  () => import("./LocationPickerMap"),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-80 items-center justify-center rounded-xl bg-slate-100 text-sm text-slate-500">
        Loading map...
      </div>
    ),
  }
);

interface OrganizationLocationPickerProps {
  address: string;
  onAddressChange: (address: string) => void;
  latitude: number | null;
  longitude: number | null;
  onLocationChange: (latitude: number, longitude: number) => void;
  locationConfirmed: boolean;
  onConfirmationChange: (confirmed: boolean) => void;
  addressLabel?: string;
  addressPlaceholder?: string;
  mapLabel?: string;
  confirmationLabel?: string;
}

interface SearchResult {
  place_id: number;
  display_name: string;
  lat: string;
  lon: string;
}

export default function OrganizationLocationPicker({
  address,
  onAddressChange,
  latitude,
  longitude,
  onLocationChange,
  locationConfirmed,
  onConfirmationChange,
  addressLabel = "Organization Address",
  addressPlaceholder = "Enter your organization's address",
  mapLabel = "Pinpoint Your Organization",
  confirmationLabel = "I confirm that the address and map marker represent my organization's actual location.",
}: OrganizationLocationPickerProps) {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function searchLocation() {
    const query = address.trim();

    if (!query) {
      setError("Enter an address or place name to search.");
      setResults([]);
      return;
    }

    setLoading(true);
    setError("");
    setResults([]);

    try {
      const params = new URLSearchParams({
        q: query,
        format: "jsonv2",
        limit: "5",
        countrycodes: "in",
      });

      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?${params.toString()}`,
        {
          headers: {
            Accept: "application/json",
            "Accept-Language": "en",
          },
        }
      );

      if (!response.ok) {
        throw new Error("Location search is currently unavailable.");
      }

      const data: SearchResult[] = await response.json();

      if (data.length === 0) {
        setError("No matching places found. Try a more specific address.");
        return;
      }

      setResults(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not search for this location."
      );
    } finally {
      setLoading(false);
    }
  }

  function selectResult(result: SearchResult) {
    onAddressChange(result.display_name);
    onLocationChange(Number(result.lat), Number(result.lon));
    onConfirmationChange(false);
    setResults([]);
    setError("");
  }

  function handleMapLocationChange(lat: number, lon: number) {
    onLocationChange(lat, lon);
    onConfirmationChange(false);
  }

  return (
    <div className="space-y-4">
      <div>
        <label
          htmlFor="organization-address"
          className="mb-2 block text-sm font-medium text-slate-700"
        >
          {addressLabel}
        </label>

        <div className="flex gap-2">
          <input
            id="organization-address"
            type="text"
            value={address}
            onChange={(event) => {
              onAddressChange(event.target.value);
              onConfirmationChange(false);
              setResults([]);
              setError("");
            }}
            placeholder={addressPlaceholder}
            className="min-w-0 flex-1 rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none transition focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100"
          />

          <button
            type="button"
            onClick={searchLocation}
            disabled={loading}
            className="flex shrink-0 items-center gap-2 rounded-xl bg-[#172B4D] px-4 py-3 text-sm font-medium text-white transition hover:bg-[#243D64] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <Loader2 size={17} className="animate-spin" />
            ) : (
              <Search size={17} />
            )}
            <span className="hidden sm:inline">Search</span>
          </button>
        </div>

        {error && (
          <p className="mt-2 text-sm text-red-600">{error}</p>
        )}

        {results.length > 0 && (
          <div className="mt-2 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            {results.map((result) => (
              <button
                key={result.place_id}
                type="button"
                onClick={() => selectResult(result)}
                className="flex w-full items-start gap-3 border-b border-slate-100 px-4 py-3 text-left text-sm last:border-b-0 hover:bg-slate-50"
              >
                <MapPin
                  size={17}
                  className="mt-0.5 shrink-0 text-[#E98B45]"
                />
                <span className="text-slate-700">
                  {result.display_name}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div>
        <p className="mb-2 text-sm font-medium text-slate-700">
          {mapLabel}
        </p>

        <LocationPickerMap
          latitude={latitude}
          longitude={longitude}
          onLocationChange={handleMapLocationChange}
        />

        <p className="mt-2 text-xs text-slate-500">
          Search for your address, select a result, and adjust the marker
          if necessary. You can also click anywhere on the map to place it.
        </p>
      </div>

      {latitude !== null && longitude !== null && (
        <div className="rounded-xl bg-slate-50 p-3 text-sm text-slate-600">
          <p className="font-medium text-slate-700">
            Selected coordinates
          </p>
          <p className="mt-1">
            Latitude: {latitude.toFixed(6)}
          </p>
          <p>
            Longitude: {longitude.toFixed(6)}
          </p>
        </div>
      )}

      <label className="flex cursor-pointer items-start gap-3 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={locationConfirmed}
          onChange={(event) =>
            onConfirmationChange(event.target.checked)
          }
          disabled={
            !address.trim() ||
            latitude === null ||
            longitude === null
          }
          className="mt-0.5 h-4 w-4 accent-[#E98B45]"
        />
        <span>{confirmationLabel}</span>
      </label>
    </div>
  );
}
