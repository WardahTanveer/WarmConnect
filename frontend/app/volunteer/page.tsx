
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldCheck,
  LayoutDashboard,
  ClipboardList,
  Truck,
  MapPin,
  Clock,
  Package,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  LogOut,
  Menu,
  X,
  Search,
  Navigation,
  CalendarDays,
  CircleCheck,
} from "lucide-react";
import {
  getAvailableDeliveries,
  getMyDeliveries,
  claimDelivery as claimDeliveryApi,
  releaseDelivery as releaseDeliveryApi,
  updateDeliveryStatus as updateDeliveryStatusApi,
  updateDeliveryLocation,
  confirmDeliveryReceipt,
  type Delivery as ApiDelivery,
} from "@/services/volunteer/volunteer.service";
import ProtectedRoute from "../../components/auth/protected-route";
import DeliveryDetailsModal from "../../components/deliveries/DeliveryDetailsModal";
import { USER_ROLES } from "../../src/lib/auth/roles";
import type {
  Delivery,
  DeliveryStatus,
  Coordinates,
} from "@/types/delivery";

function getCoordinates(
  latitude?: number | string | null,
  longitude?: number | string | null
): Coordinates | undefined {
  const lat = Number(latitude);
  const lng = Number(longitude);

  if (
    latitude === null ||
    latitude === undefined ||
    longitude === null ||
    longitude === undefined ||
    !Number.isFinite(lat) ||
    !Number.isFinite(lng) ||
    lat < -90 ||
    lat > 90 ||
    lng < -180 ||
    lng > 180
  ) {
    return undefined;
  }

  return { latitude: lat, longitude: lng };
}

function mapDelivery(
  delivery: ApiDelivery,
  isMine: boolean
): Delivery {
  const statusMap: Record<string, DeliveryStatus> = {
    available: "Available",
    claimed: "Claimed",
    picked_up: "Picked Up",
    in_transit: "In Transit",
    delivered: "Delivered",
  };

  const firstAllocation = delivery.allocations?.[0];
  const item =
    delivery.item_name ||
    firstAllocation?.inventory?.item_name ||
    firstAllocation?.request?.item_name ||
    "Relief supplies";

  const quantity =
    delivery.quantity ??
    delivery.allocations?.reduce(
      (total, allocation) => total + Number(allocation.quantity || 0),
      0
    ) ??
    0;

  const centre = delivery.source_collection_centre;
  const shelter = delivery.destination_shelter;

  const urgencyValue =
    delivery.urgency ||
    firstAllocation?.request?.urgency ||
    "";

  const pickupCoordinates = getCoordinates(
    centre?.latitude,
    centre?.longitude
  );

  const deliveryCoordinates = getCoordinates(
    shelter?.latitude,
    shelter?.longitude
  );

  return {
    id: delivery.delivery_id,
    shelter: shelter?.name || `Shelter ${shelter?.shelter_id || delivery.shelter_id || ""}`,
    centre: centre?.name || `Centre ${centre?.centre_id || delivery.centre_id || ""}`,
    item,
    quantity,
    urgency: ["urgent", "high", "critical"].includes(
      urgencyValue.toLowerCase()
    )
      ? "Urgent"
      : "Normal",
    pickupLocation: centre?.address || "Pickup address unavailable",
    deliveryLocation:
      shelter?.address ||
      delivery.delivery_address ||
      "Destination address unavailable",
    pickupCoordinates,
    deliveryCoordinates,
    date: new Date(delivery.created_at).toLocaleDateString(),
    status: statusMap[delivery.status] || "Available",
    volunteer: isMine ? "You" : undefined,
  };
}

export default function VolunteerDashboard() {
  const [deliveries, setDeliveries] = useState<Delivery[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("Available");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [success, setSuccess] = useState("");
  const [selectedDelivery, setSelectedDelivery] =
    useState<Delivery | null>(null);
  const [volunteerCoordinates, setVolunteerCoordinates] =
    useState<Coordinates | null>(null);
  const [trackingMessage, setTrackingMessage] = useState("");

  async function refreshDeliveries() {
    const [available, mine] = await Promise.all([
      getAvailableDeliveries(),
      getMyDeliveries(),
    ]);

    setDeliveries([
      ...available.map((delivery) => mapDelivery(delivery, false)),
      ...mine.map((delivery) => mapDelivery(delivery, true)),
    ]);
  }

  useEffect(() => {
    async function loadDeliveries() {
      try {
        setLoading(true);
        setError("");
        await refreshDeliveries();
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to load deliveries."
        );
      } finally {
        setLoading(false);
      }
    }

    loadDeliveries();
  }, []);

  const available = deliveries.filter(
    (delivery) => delivery.status === "Available"
  );

  const claimed = deliveries.filter(
    (delivery) =>
      delivery.volunteer === "You" &&
      delivery.status === "Claimed"
  );

  const inTransit = deliveries.filter(
    (delivery) => delivery.status === "In Transit"
  );

  const delivered = deliveries.filter(
    (delivery) =>
      delivery.volunteer === "You" &&
      delivery.status === "Delivered"
  );

  const activeDeliveries = deliveries.filter(
    (delivery) =>
      delivery.volunteer === "You" &&
      ["Claimed", "Picked Up", "In Transit"].includes(
        delivery.status
      )
  );

  const trackingIds = activeDeliveries
    .filter((delivery) => delivery.status === "In Transit")
    .map((delivery) => delivery.id);

  const trackingKey = trackingIds.join("|");

  // Track the volunteer's GPS position while at least one
  // assigned delivery is in transit. Send updates every 10 seconds.
  useEffect(() => {
    if (!trackingKey) {
      setVolunteerCoordinates(null);
      setTrackingMessage("");
      return;
    }

    if (!navigator.geolocation) {
      setTrackingMessage(
        "Location tracking is not supported by this browser."
      );
      return;
    }

    const deliveryIds = trackingKey.split("|");
    let latestPosition: Coordinates | null = null;
    let intervalId: ReturnType<typeof setInterval> | undefined;
    let sending = false;

    setTrackingMessage("Requesting your location...");

    async function sendLocation() {
      if (!latestPosition || sending) return;

      sending = true;

      try {
        await Promise.all(
          deliveryIds.map((id) =>
            updateDeliveryLocation(id, latestPosition!)
          )
        );

        setTrackingMessage("Your live location is being shared.");
      } catch (err) {
        setTrackingMessage(
          err instanceof Error
            ? `Location update failed: ${err.message}`
            : "Unable to update your live location."
        );
      } finally {
        sending = false;
      }
    }

    const watchId = navigator.geolocation.watchPosition(
      (position) => {
        latestPosition = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        };

        setVolunteerCoordinates(latestPosition);

        if (!intervalId) {
          void sendLocation();
          intervalId = setInterval(() => {
            void sendLocation();
          }, 10000);
        }
      },
      (geoError) => {
        const messages: Record<number, string> = {
          1: "Location permission was denied. Enable location access to share your live position.",
          2: "Your current location is unavailable.",
          3: "Location request timed out. Waiting for another GPS update.",
        };

        setTrackingMessage(
          messages[geoError.code] || "Unable to access your location."
        );
      },
      {
        enableHighAccuracy: true,
        maximumAge: 5000,
        timeout: 20000,
      }
    );

    return () => {
      navigator.geolocation.clearWatch(watchId);

      if (intervalId) {
        clearInterval(intervalId);
      }
    };
  }, [trackingKey]);

  const filteredDeliveries = deliveries.filter((delivery) => {
    const matchesSearch =
      `${delivery.id} ${delivery.shelter} ${delivery.centre} ${delivery.item}`
        .toLowerCase()
        .includes(search.toLowerCase());

    const matchesFilter =
      filter === "All" ||
      delivery.status === filter ||
      (filter === "My Tasks" && delivery.volunteer === "You");

    return matchesSearch && matchesFilter;
  });

  async function updateStatus(
    id: string,
    status: DeliveryStatus
  ) {
    const statusMap: Partial<
      Record<DeliveryStatus, "picked_up" | "in_transit">
    > = {
      "Picked Up": "picked_up",
      "In Transit": "in_transit",
    };

    const apiStatus = statusMap[status];
    if (!apiStatus) return;

    const labels: Record<string, string> = {
      "Picked Up": "Pickup confirmed. Resources are now with you.",
      "In Transit": "Delivery marked as in transit.",
    };

    try {
      setError("");
      setSuccess("");

      await updateDeliveryStatusApi(id, apiStatus);
      await refreshDeliveries();

      setSuccess(`${id}: ${labels[status]}`);
      setSelectedDelivery(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update this delivery."
      );
    }
  }

  async function handleClaimDelivery(id: string) {
    try {
      setError("");
      setSuccess("");

      await claimDeliveryApi(id);
      await refreshDeliveries();

      setSuccess(`${id}: Delivery task successfully claimed.`);
      setSelectedDelivery(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to claim this delivery."
      );
    }
  }

  async function handleReleaseDelivery(id: string) {
    try {
      setError("");
      setSuccess("");

      await releaseDeliveryApi(id);
      await refreshDeliveries();

      setSuccess(`${id}: Delivery task successfully released.`);
      setSelectedDelivery(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to release this delivery."
      );
    }
  }

  async function handleConfirmReceipt(id: string, otp: string) {
    try {
      setError("");
      setSuccess("");

      await confirmDeliveryReceipt(id, otp);
      await refreshDeliveries();

      setSuccess(
        `${id}: Delivery receipt confirmed successfully.`
      );
      setSelectedDelivery(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to confirm delivery receipt."
      );
    }
  }

  function statusColor(status: DeliveryStatus) {
    switch (status) {
      case "Available":
        return "bg-blue-50 text-blue-700";
      case "Claimed":
        return "bg-amber-50 text-amber-700";
      case "Picked Up":
        return "bg-purple-50 text-purple-700";
      case "In Transit":
        return "bg-orange-50 text-orange-700";
      case "Delivered":
        return "bg-green-50 text-green-700";
    }
  }

  function nextAction(status: DeliveryStatus) {
    switch (status) {
      case "Claimed":
        return {
          label: "Confirm Pickup",
          next: "Picked Up" as DeliveryStatus,
        };
      case "Picked Up":
        return {
          label: "Start Delivery",
          next: "In Transit" as DeliveryStatus,
        };
      default:
        return null;
    }
  }

  return (
    <ProtectedRoute allowedRoles={[USER_ROLES.VOLUNTEER]}>
      <main className="min-h-screen bg-[#F5F3EE] text-slate-800">
        {/* Mobile Header */}
        <header className="flex items-center justify-between border-b bg-white px-5 py-4 lg:hidden">
          <div className="flex items-center gap-2 font-bold text-[#172B4D]">
            <ShieldCheck className="text-[#E98B45]" />
            WarmConnect
          </div>

          <button
            onClick={() => setMobileMenu(!mobileMenu)}
            aria-label="Toggle menu"
            className="rounded-lg p-2 hover:bg-slate-100"
          >
            {mobileMenu ? <X /> : <Menu />}
          </button>
        </header>

        <div className="flex min-h-screen">
          {/* Sidebar */}
          <aside
            className={`${
              mobileMenu ? "block" : "hidden"
            } fixed inset-y-0 left-0 z-40 w-64 border-r border-slate-200 bg-white lg:block`}
          >
            <div className="flex h-20 items-center gap-3 border-b px-6">
              <div className="rounded-xl bg-[#172B4D] p-2.5 text-white">
                <ShieldCheck size={24} />
              </div>

              <div>
                <h1 className="font-bold text-[#172B4D]">
                  WarmConnect
                </h1>
                <p className="text-xs text-slate-500">
                  Winter Relief Network
                </p>
              </div>
            </div>

            <div className="px-4 py-6">
              <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                Volunteer Workspace
              </p>

              <nav className="space-y-1">
                <Link
                  href="/volunteer"
                  className="flex items-center gap-3 rounded-lg bg-orange-50 px-3 py-3 font-semibold text-[#172B4D]"
                >
                  <LayoutDashboard size={19} />
                  Overview
                </Link>

                <a
                  href="#deliveries"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <ClipboardList size={19} />
                  Delivery Tasks
                </a>

                <a
                  href="#my-deliveries"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <Truck size={19} />
                  My Deliveries
                </a>

                <a
                  href="#activity"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <CircleCheck size={19} />
                  Delivery Activity
                </a>
              </nav>
            </div>

            <div className="absolute bottom-0 w-full border-t p-4">
              <div className="mb-3 rounded-xl bg-slate-50 p-3">
                <p className="text-sm font-semibold text-[#172B4D]">
                  Relief Volunteer
                </p>
                <p className="text-xs text-slate-500">
                  Volunteer Workspace
                </p>
              </div>

              <Link
                href="/login"
                className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-600 hover:bg-slate-100"
              >
                <LogOut size={18} />
                Sign Out
              </Link>
            </div>
          </aside>

          {/* Main Content */}
          <section className="min-w-0 flex-1 lg:ml-64">
            <header className="hidden h-20 items-center justify-between border-b bg-white px-8 lg:flex">
              <div>
                <p className="text-sm text-slate-500">
                  Volunteer Workspace
                </p>
                <h2 className="text-lg font-bold text-[#172B4D]">
                  Delivery Coordination
                </h2>
              </div>

              <div className="rounded-full bg-orange-50 px-4 py-2 text-sm font-semibold text-[#172B4D]">
                Volunteer Account
              </div>
            </header>

            <div className="mx-auto max-w-7xl space-y-8 p-5 md:p-8">
              {/* Welcome Banner */}
              <div className="rounded-2xl bg-[#172B4D] p-7 text-white">
                <p className="text-sm text-slate-300">
                  Volunteer Operations
                </p>

                <h1 className="mt-2 text-2xl font-bold md:text-3xl">
                  Welcome to WarmConnect
                </h1>

                <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">
                  Help winter relief resources reach people who need them.
                  Claim delivery tasks, coordinate pickups and confirm deliveries.
                </p>

                <a
                  href="#deliveries"
                  className="mt-6 flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932] sm:inline-flex"
                >
                  <Truck size={18} />
                  Find Delivery Tasks
                  <ArrowRight size={18} />
                </a>
              </div>

              {success && (
                <div
                  role="status"
                  className="rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700"
                >
                  {success}
                </div>
              )}

              {error && (
                <div
                  role="alert"
                  className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
                >
                  {error}
                </div>
              )}

              {/* Location Tracking Status */}
              {trackingKey && (
                <div className="flex items-start gap-3 rounded-xl border border-orange-100 bg-white p-4 shadow-sm">
                  <div className="rounded-lg bg-orange-50 p-2 text-orange-600">
                    <Navigation size={20} />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-[#172B4D]">
                      Live Location Tracking
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {trackingMessage || "Waiting for GPS location..."}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">
                      Your location is periodically shared for your active
                      in-transit deliveries.
                    </p>
                  </div>
                </div>
              )}

              {/* KPI Cards */}
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">
                      Available Tasks
                    </p>
                    <ClipboardList className="text-[#E98B45]" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {available.length}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Ready to be claimed
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">
                      My Active Deliveries
                    </p>
                    <Truck className="text-purple-500" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {activeDeliveries.length}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Claimed or on the way
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">In Transit</p>
                    <Navigation className="text-orange-500" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {inTransit.length}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Currently being delivered
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">
                      Completed Deliveries
                    </p>
                    <CheckCircle2 className="text-green-500" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {delivered.length}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Receipt confirmed
                  </p>
                </div>
              </div>

              {/* Urgent Tasks */}
              {available.some((delivery) => delivery.urgency === "Urgent") && (
                <div className="flex gap-4 rounded-xl border border-red-100 bg-white p-6 shadow-sm">
                  <div className="rounded-xl bg-red-50 p-3 text-red-600">
                    <AlertTriangle size={24} />
                  </div>

                  <div className="flex-1">
                    <h2 className="font-bold text-[#172B4D]">
                      Urgent Delivery Tasks
                    </h2>

                    <p className="mt-1 text-sm text-slate-500">
                      Some delivery tasks are marked urgent. Prioritize them
                      where possible to help meet immediate winter relief needs.
                    </p>

                    <a
                      href="#deliveries"
                      className="mt-3 inline-flex items-center gap-2 text-sm font-semibold text-red-600 hover:underline"
                    >
                      View urgent tasks
                      <ArrowRight size={16} />
                    </a>
                  </div>
                </div>
              )}

              {/* My Active Deliveries */}
              <div
                id="my-deliveries"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="border-b p-6">
                  <h2 className="font-bold text-[#172B4D]">
                    My Active Deliveries
                  </h2>

                  <p className="mt-1 text-sm text-slate-500">
                    Manage your claimed deliveries and update their progress.
                  </p>
                </div>

                {activeDeliveries.length === 0 ? (
                  <div className="p-10 text-center">
                    <Truck className="mx-auto text-slate-300" size={35} />
                    <p className="mt-3 font-semibold text-[#172B4D]">
                      No active deliveries
                    </p>
                    <p className="mt-1 text-sm text-slate-500">
                      Claim an available task to get started.
                    </p>
                  </div>
                ) : (
                  <div className="divide-y divide-slate-100">
                    {activeDeliveries.map((delivery) => {
                      const action = nextAction(delivery.status);

                      return (
                        <div
                          key={delivery.id}
                          className="flex flex-col justify-between gap-5 p-6 lg:flex-row lg:items-center"
                        >
                          <div className="flex gap-4">
                            <div className="h-fit rounded-xl bg-orange-50 p-3 text-[#E98B45]">
                              <Package size={23} />
                            </div>

                            <div>
                              <div className="flex flex-wrap items-center gap-2">
                                <h3 className="font-bold text-[#172B4D]">
                                  {delivery.id}
                                </h3>

                                <span
                                  className={`rounded-full px-3 py-1 text-xs font-semibold ${statusColor(
                                    delivery.status
                                  )}`}
                                >
                                  {delivery.status}
                                </span>
                              </div>

                              <p className="mt-1 text-sm text-slate-600">
                                {delivery.item} · {delivery.quantity} units
                              </p>

                              <p className="mt-2 text-sm text-slate-500">
                                Destination: {delivery.shelter}
                              </p>

                              <div className="mt-3 space-y-2 text-xs text-slate-500">
                                <div className="flex items-start gap-2">
                                  <MapPin size={15} className="mt-0.5 shrink-0" />
                                  <span>Pickup: {delivery.pickupLocation}</span>
                                </div>

                                <div className="flex items-start gap-2">
                                  <Navigation size={15} className="mt-0.5 shrink-0" />
                                  <span>Drop-off: {delivery.deliveryLocation}</span>
                                </div>
                              </div>
                            </div>
                          </div>

                          <div className="flex flex-wrap gap-3 lg:justify-end">
                            {action && (
                              <button
                                onClick={() =>
                                  updateStatus(delivery.id, action.next)
                                }
                                className="flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-4 py-3 text-sm font-semibold text-white hover:bg-[#d77932]"
                              >
                                {action.label}
                                <ArrowRight size={16} />
                              </button>
                            )}

                            {delivery.status === "In Transit" && (
                              <button
                                onClick={() => setSelectedDelivery(delivery)}
                                className="flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-4 py-3 text-sm font-semibold text-white hover:bg-[#d77932]"
                              >
                                Confirm Receipt
                                <ArrowRight size={16} />
                              </button>
                            )}

                            <button
                              onClick={() => setSelectedDelivery(delivery)}
                              className="rounded-lg border border-slate-200 px-4 py-3 text-sm font-semibold text-[#172B4D] hover:bg-slate-50"
                            >
                              View Details
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Available Tasks */}
              <div
                id="deliveries"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-col justify-between gap-4 border-b p-6 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="font-bold text-[#172B4D]">
                      Delivery Tasks
                    </h2>

                    <p className="mt-1 text-sm text-slate-500">
                      Find and claim deliveries that fit your availability.
                    </p>
                  </div>

                  <div className="relative">
                    <Search
                      size={17}
                      className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                    <input
                      value={search}
                      onChange={(event) => setSearch(event.target.value)}
                      placeholder="Search tasks..."
                      className="w-full rounded-lg border border-slate-200 py-2 pl-9 pr-4 text-sm outline-none focus:border-[#E98B45] sm:w-64"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 border-b px-6 py-4">
                  {[
                    "All",
                    "Available",
                    "My Tasks",
                    "In Transit",
                    "Delivered",
                  ].map((item) => (
                    <button
                      key={item}
                      onClick={() => setFilter(item)}
                      className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
                        filter === item
                          ? "bg-[#172B4D] text-white"
                          : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                      }`}
                    >
                      {item}
                    </button>
                  ))}
                </div>

                <div className="divide-y divide-slate-100">
                  {loading ? (
                    <div className="p-8 text-center text-sm text-slate-500">
                      Loading delivery tasks...
                    </div>
                  ) : filteredDeliveries.length === 0 ? (
                    <div className="p-8 text-center text-sm text-slate-500">
                      No delivery tasks found.
                    </div>
                  ) : (
                    filteredDeliveries.map((delivery) => (
                      <div
                        key={delivery.id}
                        className="flex flex-col justify-between gap-5 p-6 lg:flex-row lg:items-center"
                      >
                        <div className="flex gap-4">
                          <div className="h-fit rounded-xl bg-slate-100 p-3 text-[#172B4D]">
                            <Package size={23} />
                          </div>

                          <div>
                            <div className="flex flex-wrap items-center gap-2">
                              <h3 className="font-bold text-[#172B4D]">
                                {delivery.id}
                              </h3>

                              <span
                                className={`rounded-full px-3 py-1 text-xs font-semibold ${statusColor(
                                  delivery.status
                                )}`}
                              >
                                {delivery.status}
                              </span>

                              {delivery.urgency === "Urgent" && (
                                <span className="rounded-full bg-red-50 px-3 py-1 text-xs font-semibold text-red-600">
                                  Urgent
                                </span>
                              )}
                            </div>

                            <p className="mt-2 text-sm text-slate-600">
                              {delivery.item} · {delivery.quantity} units
                            </p>

                            <p className="mt-1 text-sm text-slate-500">
                              Destination: {delivery.shelter}
                            </p>

                            <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
                              <span className="flex items-center gap-1.5">
                                <Package size={14} />
                                {delivery.centre}
                              </span>

                              <span className="flex items-center gap-1.5">
                                <CalendarDays size={14} />
                                {delivery.date}
                              </span>
                            </div>
                          </div>
                        </div>

                        <div className="flex flex-wrap gap-3 lg:justify-end">
                          {delivery.status === "Available" ? (
                            <button
                              onClick={() => handleClaimDelivery(delivery.id)}
                              className="flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 text-sm font-semibold text-white hover:bg-[#d77932]"
                            >
                              Claim Delivery
                              <ArrowRight size={16} />
                            </button>
                          ) : delivery.volunteer === "You" ? (
                            <button
                              onClick={() => setSelectedDelivery(delivery)}
                              className="rounded-lg border border-slate-200 px-4 py-3 text-sm font-semibold text-[#172B4D] hover:bg-slate-50"
                            >
                              Manage Delivery
                            </button>
                          ) : (
                            <span className="rounded-lg bg-slate-100 px-4 py-3 text-xs text-slate-500">
                              Assigned to another volunteer
                            </span>
                          )}

                          <button
                            onClick={() => setSelectedDelivery(delivery)}
                            className="rounded-lg border border-slate-200 px-4 py-3 text-sm font-semibold text-[#172B4D] hover:bg-slate-50"
                          >
                            Details
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <div className="border-t px-6 py-4 text-xs text-slate-400">
                  {filteredDeliveries.length} delivery tasks shown
                </div>
              </div>

              {/* Activity Summary */}
              <div id="activity" className="grid gap-5 md:grid-cols-3">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-amber-50 p-2 text-amber-600">
                      <Clock size={20} />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-[#172B4D]">
                        Awaiting Pickup
                      </p>
                      <p className="text-xs text-slate-500">
                        {claimed.length} claimed tasks
                      </p>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-orange-50 p-2 text-orange-600">
                      <Truck size={20} />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-[#172B4D]">
                        On the Way
                      </p>
                      <p className="text-xs text-slate-500">
                        {inTransit.length} in transit
                      </p>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-green-50 p-2 text-green-600">
                      <CheckCircle2 size={20} />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-[#172B4D]">
                        Completed
                      </p>
                      <p className="text-xs text-slate-500">
                        {delivered.length} delivery confirmations
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Footer */}
              <div className="flex flex-col justify-between gap-3 rounded-xl border border-orange-100 bg-orange-50 p-5 sm:flex-row sm:items-center">
                <div>
                  <h3 className="font-semibold text-[#172B4D]">
                    Every delivery makes a difference
                  </h3>
                  <p className="mt-1 text-sm text-slate-600">
                    Help ensure winter relief reaches the people who need it most.
                  </p>
                </div>

                <div className="flex items-center gap-2 text-sm font-semibold text-[#E98B45]">
                  <ShieldCheck size={20} />
                  WarmConnect Volunteer
                </div>
              </div>
            </div>
          </section>
        </div>

        {/* Delivery Details Modal */}
        {selectedDelivery && (
          <DeliveryDetailsModal
            delivery={selectedDelivery}
            onClose={() => setSelectedDelivery(null)}
            onClaim={handleClaimDelivery}
            onUpdateStatus={updateStatus}
            onRelease={handleReleaseDelivery}
            onConfirmReceipt={handleConfirmReceipt}
            volunteerCoordinates={volunteerCoordinates}
          />
        )}
      </main>
    </ProtectedRoute>
  );
}
