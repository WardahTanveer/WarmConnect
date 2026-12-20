
"use client";

import { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import {
  Truck,
  MapPin,
  RefreshCw,
  X,
  Package,
  Clock3,
  UserRound,
  Copy,
  Check,
  KeyRound,
} from "lucide-react";
import { apiRequest } from "@/lib/api";
import { generateDeliveryConfirmationOTP } from "@/services/shelter/shelter.service";
import type { Coordinates } from "@/types/delivery";

const DeliveryMap = dynamic(
  () => import("./DeliveryMap"),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-64 items-center justify-center rounded-xl bg-slate-100 text-sm text-slate-500">
        Loading delivery map...
      </div>
    ),
  }
);

type DeliveryStatus =
  | "available"
  | "claimed"
  | "picked_up"
  | "in_transit"
  | "delivered"
  | string;

type Organization = {
  name?: string;
  address?: string;
  latitude?: number | string | null;
  longitude?: number | string | null;
};

type DeliveryAllocation = {
  allocation_id: string;
  quantity: number;
  status: string;
  inventory?: {
    item_name?: string;
    category?: string;
    condition?: string;
    address?: string;
  };
  request?: {
    item_name?: string;
    category?: string;
    urgency?: string;
    address?: string;
  };
};

type LiveLocation = {
  latitude?: number | string;
  longitude?: number | string;
  updated_at?: string;
  expires_in?: number | string;
};

type DeliveryRecord = {
  delivery_id: string;
  status: DeliveryStatus;
  created_at?: string;
  volunteer_id?: string;
  allocations: DeliveryAllocation[];
  source_collection_centre?: Organization | null;
  destination_shelter?: Organization | null;
  live_location?: LiveLocation | null;
};

type DeliveryListResponse = {
  success: boolean;
  count: number;
  deliveries: DeliveryRecord[];
  message?: string;
};

interface DeliveryTrackingPanelProps {
  title?: string;
  description?: string;
  enableConfirmationOTP?: boolean;
  refreshKey?: number;
}

function parseCoordinates(
  latitude?: number | string | null,
  longitude?: number | string | null
): Coordinates | null {
  if (
    latitude === null ||
    latitude === undefined ||
    longitude === null ||
    longitude === undefined
  ) {
    return null;
  }

  const parsedLatitude = Number(latitude);
  const parsedLongitude = Number(longitude);

  if (
    !Number.isFinite(parsedLatitude) ||
    !Number.isFinite(parsedLongitude) ||
    parsedLatitude < -90 ||
    parsedLatitude > 90 ||
    parsedLongitude < -180 ||
    parsedLongitude > 180
  ) {
    return null;
  }

  return {
    latitude: parsedLatitude,
    longitude: parsedLongitude,
  };
}

function formatStatus(status: string) {
  return status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function statusClasses(status: string) {
  switch (status) {
    case "delivered":
      return "bg-emerald-50 text-emerald-700";
    case "in_transit":
      return "bg-blue-50 text-blue-700";
    case "picked_up":
      return "bg-indigo-50 text-indigo-700";
    case "claimed":
      return "bg-amber-50 text-amber-700";
    default:
      return "bg-slate-100 text-slate-600";
  }
}

function formatDate(value?: string) {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Not available";

  return date.toLocaleString();
}

function DeliveryDetails({
  delivery,
  onClose,
  enableConfirmationOTP,
}: {
  delivery: DeliveryRecord;
  onClose: () => void;
  enableConfirmationOTP: boolean;
}) {
  const centre = delivery.source_collection_centre;
  const shelter = delivery.destination_shelter;

  const [generatingOTP, setGeneratingOTP] = useState(false);
  const [otp, setOtp] = useState("");
  const [otpExpiry, setOtpExpiry] = useState(0);
  const [otpError, setOtpError] = useState("");
  const [copied, setCopied] = useState(false);

  const pickupCoordinates = parseCoordinates(
    centre?.latitude,
    centre?.longitude
  );

  const deliveryCoordinates = parseCoordinates(
    shelter?.latitude,
    shelter?.longitude
  );

  const volunteerCoordinates = parseCoordinates(
    delivery.live_location?.latitude,
    delivery.live_location?.longitude
  );

  const handleGenerateOTP = async () => {
    setGeneratingOTP(true);
    setOtpError("");
    setOtp("");
    setCopied(false);

    try {
      const result = await generateDeliveryConfirmationOTP(
        delivery.delivery_id
      );

      setOtp(result.otp);
      setOtpExpiry(result.expires_in);
    } catch (error) {
      setOtpError(
        error instanceof Error
          ? error.message
          : "Unable to generate the confirmation OTP."
      );
    } finally {
      setGeneratingOTP(false);
    }
  };

  const handleCopyOTP = async () => {
    try {
      await navigator.clipboard.writeText(otp);
      setCopied(true);
    } catch {
      setOtpError("Unable to copy the OTP. Please copy it manually.");
    }
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center overflow-y-auto bg-slate-950/60 p-4">
      <div className="my-auto max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-2xl bg-white shadow-2xl">
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-5">
          <div>
            <h2 className="text-lg font-bold text-[#172B4D]">
              Delivery Details
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              {delivery.delivery_id}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close delivery details"
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
          >
            <X size={20} />
          </button>
        </div>

        <div className="space-y-6 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span
              className={`rounded-full px-3 py-1.5 text-xs font-semibold ${statusClasses(delivery.status)}`}
            >
              {formatStatus(delivery.status)}
            </span>

            <span className="flex items-center gap-2 text-xs text-slate-500">
              <Clock3 size={14} />
              Created {formatDate(delivery.created_at)}
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
                <Package size={16} />
                Collection Centre
              </div>
              <p className="mt-2 font-semibold text-[#172B4D]">
                {centre?.name || "Not available"}
              </p>
              <p className="mt-1 text-sm text-slate-500">
                {centre?.address || "Address not available"}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
                <MapPin size={16} />
                Destination Shelter
              </div>
              <p className="mt-2 font-semibold text-[#172B4D]">
                {shelter?.name || "Not available"}
              </p>
              <p className="mt-1 text-sm text-slate-500">
                {shelter?.address || "Address not available"}
              </p>
            </div>
          </div>

          {delivery.volunteer_id && (
            <div className="flex items-center gap-3 rounded-xl bg-slate-50 p-4">
              <UserRound className="text-slate-500" size={19} />
              <div>
                <p className="text-xs text-slate-500">Assigned Volunteer</p>
                <p className="mt-1 break-all text-sm font-medium text-[#172B4D]">
                  {delivery.volunteer_id}
                </p>
              </div>
            </div>
          )}

          {enableConfirmationOTP && delivery.status === "in_transit" && (
            <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-5">
              <div className="flex items-start gap-3">
                <div className="rounded-lg bg-blue-100 p-2 text-blue-700">
                  <KeyRound size={20} />
                </div>
                <div className="min-w-0 flex-1">
                  <h3 className="font-semibold text-[#172B4D]">
                    Delivery Confirmation OTP
                  </h3>
                  <p className="mt-1 text-sm text-slate-600">
                    Generate a one-time code and share it with the volunteer
                    when they arrive. The code is valid for five minutes.
                  </p>

                  {otp ? (
                    <div className="mt-4 rounded-lg border border-blue-200 bg-white p-4">
                      <p className="text-xs font-medium text-slate-500">
                        Your confirmation code
                      </p>

                      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                        <p className="font-mono text-3xl font-bold tracking-[0.3em] text-[#172B4D]">
                          {otp}
                        </p>

                        <button
                          type="button"
                          onClick={() => void handleCopyOTP()}
                          className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                        >
                          {copied ? <Check size={15} /> : <Copy size={15} />}
                          {copied ? "Copied" : "Copy OTP"}
                        </button>
                      </div>

                      <p className="mt-3 text-xs text-amber-700">
                        Expires in approximately {Math.ceil(otpExpiry / 60)} minute(s).
                        Generate a new code if this one expires.
                      </p>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => void handleGenerateOTP()}
                      disabled={generatingOTP}
                      className="mt-4 inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      <KeyRound size={16} />
                      {generatingOTP ? "Generating..." : "Generate Confirmation OTP"}
                    </button>
                  )}

                  {otpError && (
                    <p className="mt-3 text-sm text-red-600">
                      {otpError}
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}

          {pickupCoordinates && deliveryCoordinates ? (
            <div>
              <DeliveryMap
                pickupCoordinates={pickupCoordinates}
                deliveryCoordinates={deliveryCoordinates}
                pickupLocation={centre?.name || "Collection Centre"}
                deliveryLocation={shelter?.name || "Shelter"}
                volunteerCoordinates={volunteerCoordinates}
              />

              {volunteerCoordinates && (
                <p className="mt-2 text-xs text-emerald-700">
                  Volunteer location last updated:{" "}
                  {formatDate(delivery.live_location?.updated_at)}
                </p>
              )}
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-5 text-center text-sm text-slate-500">
              Route map is unavailable because one or both organization locations are missing.
            </div>
          )}

          <div>
            <div className="mb-3 flex items-center justify-between">
              <h3 className="font-semibold text-[#172B4D]">
                Allocated Items
              </h3>
              <span className="text-xs text-slate-500">
                {delivery.allocations.length} allocation(s)
              </span>
            </div>

            <div className="overflow-hidden rounded-xl border border-slate-200">
              {delivery.allocations.length > 0 ? (
                <div className="divide-y divide-slate-100">
                  {delivery.allocations.map((allocation) => (
                    <div
                      key={allocation.allocation_id}
                      className="flex flex-wrap items-center justify-between gap-3 p-4"
                    >
                      <div>
                        <p className="font-medium text-[#172B4D]">
                          {allocation.request?.item_name ||
                            allocation.inventory?.item_name ||
                            "Relief item"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {allocation.request?.category ||
                            allocation.inventory?.category ||
                            "Uncategorised"}
                          {allocation.inventory?.condition
                            ? ` · ${allocation.inventory.condition}`
                            : ""}
                        </p>
                        <p className="mt-1 text-xs text-slate-400">
                          {allocation.request?.urgency
                            ? `${formatStatus(allocation.request.urgency)} urgency · `
                            : ""}
                          {formatStatus(allocation.status)}
                        </p>
                      </div>

                      <span className="rounded-lg bg-slate-100 px-3 py-2 text-sm font-semibold text-[#172B4D]">
                        Qty: {allocation.quantity}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="p-5 text-center text-sm text-slate-500">
                  No allocation details available.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function DeliveryTrackingPanel({
  title = "Delivery Tracking",
  description = "View delivery progress, allocated items and route information.",
  enableConfirmationOTP = false,
  refreshKey = 0,
}: DeliveryTrackingPanelProps) {
  const [deliveries, setDeliveries] = useState<DeliveryRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedDelivery, setSelectedDelivery] =
    useState<DeliveryRecord | null>(null);

  const loadDeliveries = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const result = await apiRequest<DeliveryListResponse>(
        "/deliveries",
        { method: "GET" },
        true
      );

      setDeliveries(
        Array.isArray(result.deliveries) ? result.deliveries : []
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load delivery records."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDeliveries();
  }, [loadDeliveries, refreshKey]);

  return (
    <>
      <section
        id="deliveries"
        className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
              <Truck size={24} />
            </div>
            <div>
              <h2 className="font-bold text-[#172B4D]">{title}</h2>
              <p className="text-sm text-slate-500">{description}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => void loadDeliveries()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
            <button
              type="button"
              onClick={() => void loadDeliveries()}
              className="ml-2 font-semibold underline"
            >
              Retry
            </button>
          </div>
        )}

        {loading ? (
          <div className="mt-6 rounded-xl bg-slate-50 p-8 text-center text-sm text-slate-500">
            Loading delivery records...
          </div>
        ) : !error && deliveries.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center">
            <MapPin className="mx-auto text-slate-400" size={28} />
            <p className="mt-3 font-semibold text-[#172B4D]">
              No deliveries to display
            </p>
            <p className="mt-1 text-sm text-slate-500">
              Deliveries linked to your organisation will appear here.
            </p>
          </div>
        ) : (
          <div className="mt-6 space-y-3">
            {deliveries.map((delivery) => {
              const itemNames = Array.from(
                new Set(
                  delivery.allocations.map(
                    (allocation) =>
                      allocation.request?.item_name ||
                      allocation.inventory?.item_name ||
                      "Relief item"
                  )
                )
              );

              const totalQuantity = delivery.allocations.reduce(
                (total, allocation) =>
                  total + Number(allocation.quantity || 0),
                0
              );

              return (
                <button
                  key={delivery.delivery_id}
                  type="button"
                  onClick={() => setSelectedDelivery(delivery)}
                  className="flex w-full flex-col gap-3 rounded-xl border border-slate-200 p-4 text-left transition hover:border-blue-300 hover:bg-blue-50/30 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-semibold text-[#172B4D]">
                        {delivery.destination_shelter?.name || "Shelter delivery"}
                      </p>
                      <span
                        className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusClasses(delivery.status)}`}
                      >
                        {formatStatus(delivery.status)}
                      </span>
                    </div>

                    <p className="mt-1 text-sm text-slate-500">
                      From {delivery.source_collection_centre?.name || "Collection Centre"}
                    </p>

                    <p className="mt-2 text-xs text-slate-500">
                      {itemNames.join(", ")} · {totalQuantity} item(s)
                    </p>

                    <p className="mt-1 text-xs text-slate-400">
                      {formatDate(delivery.created_at)}
                    </p>
                  </div>

                  <span className="shrink-0 text-sm font-semibold text-blue-700">
                    View details →
                  </span>
                </button>
              );
            })}
          </div>
        )}
      </section>

      {selectedDelivery && (
        <DeliveryDetails
          delivery={selectedDelivery}
          onClose={() => setSelectedDelivery(null)}
          enableConfirmationOTP={enableConfirmationOTP}
        />
      )}
    </>
  );
}
