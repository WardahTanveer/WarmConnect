
"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  ShieldCheck,
  LayoutDashboard,
  Boxes,
  ClipboardList,
  Plus,
  Package,
  Truck,
  CheckCircle2,
  AlertTriangle,
  MapPin,
  LogOut,
  ArrowRight,
  X,
  Menu,
  Warehouse,
  Search,
} from "lucide-react";

import {
  getInventory,
  addInventoryItem,
  type InventoryItem as ApiInventoryItem,
} from "@/services/inventory.service";

import {
  getAllocations,
  createAllocation as createAllocationApi,
  cancelAllocation,
  type Allocation as ApiAllocation,
} from "@/services/allocation.service";

import { createDelivery } from "@/services/delivery.service";

import {
  getRequestMatches,
  type RequestMatch,
} from "@/services/matching/matching.service";

import ProtectedRoute from "../../components/auth/protected-route";
import DeliveryTrackingPanel from "../../components/deliveries/DeliveryTrackingPanel";
import { USER_ROLES } from "../../src/lib/auth/roles";

const OrganizationLocationPicker = dynamic(
  () => import("@/components/location/OrganizationLocationPicker"),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-80 items-center justify-center rounded-xl bg-slate-100 text-sm text-slate-500">
        Loading location picker...
      </div>
    ),
  }
);

type StockCondition = "New" | "Good" | "Used";

type InventoryItem = {
  id: string;
  name: string;
  category: string;
  total: number;
  reserved: number;
  dispatched: number;
  condition: StockCondition;
  location: string;
};

export default function CollectionCentreDashboard() {
  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [inventoryLoading, setInventoryLoading] = useState(true);
  const [inventoryError, setInventoryError] = useState("");

  const [matches, setMatches] = useState<RequestMatch[]>([]);
  const [matchesLoading, setMatchesLoading] = useState(true);
  const [matchesError, setMatchesError] = useState("");

  const [apiAllocations, setApiAllocations] = useState<ApiAllocation[]>([]);
  const [allocationsLoading, setAllocationsLoading] = useState(true);
  const [allocationsError, setAllocationsError] = useState("");

  const [showStockForm, setShowStockForm] = useState(false);
  const [isAddingStock, setIsAddingStock] = useState(false);
  const [showAllocationForm, setShowAllocationForm] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);

  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");

  const [stockName, setStockName] = useState("Blankets");
  const [stockCategory, setStockCategory] = useState("Winter Bedding");
  const [stockQuantity, setStockQuantity] = useState("50");
  const [stockCondition, setStockCondition] =
    useState<StockCondition>("New");

  const [stockAddress, setStockAddress] = useState("");
  const [stockLatitude, setStockLatitude] = useState<number | null>(null);
  const [stockLongitude, setStockLongitude] = useState<number | null>(null);
  const [stockLocationConfirmed, setStockLocationConfirmed] =
    useState(false);

  const [selectedMatch, setSelectedMatch] = useState<RequestMatch | null>(null);
  const [selectedInventoryId, setSelectedInventoryId] = useState("");
  const [allocationQuantity, setAllocationQuantity] = useState("10");
  const [allocationError, setAllocationError] = useState("");

  // Delivery creation
  const [selectedAllocationIds, setSelectedAllocationIds] = useState<string[]>(
    []
  );
  const [isCreatingDelivery, setIsCreatingDelivery] = useState(false);
  const [deliveryError, setDeliveryError] = useState("");

  useEffect(() => {
    async function fetchInventory() {
      try {
        setInventoryLoading(true);
        setInventoryError("");

        const response = await getInventory();

        const formattedInventory: InventoryItem[] =
          response.inventory.map((item: ApiInventoryItem) => ({
            id: item.inventory_id,
            name: item.item_name,
            category: item.category,
            total: item.quantity,
            reserved: item.allocated_quantity,
            dispatched: item.dispatched_quantity,
            condition: (
              item.condition.charAt(0).toUpperCase() +
              item.condition.slice(1)
            ) as StockCondition,
            location: item.address || "Centre location",
          }));

        setInventory(formattedInventory);
      } catch (error) {
        setInventoryError(
          error instanceof Error ? error.message : "Failed to load inventory."
        );
      } finally {
        setInventoryLoading(false);
      }
    }

    fetchInventory();
  }, []);

  useEffect(() => {
    async function fetchMatches() {
      try {
        setMatchesLoading(true);
        setMatchesError("");

        const response = await getRequestMatches();
        setMatches(response.matches);
      } catch (error) {
        setMatchesError(
          error instanceof Error
            ? error.message
            : "Failed to load matching results."
        );
      } finally {
        setMatchesLoading(false);
      }
    }

    fetchMatches();
  }, []);

  useEffect(() => {
    const fetchAllocations = async () => {
      try {
        setAllocationsLoading(true);
        setAllocationsError("");

        const response = await getAllocations();

        if (response.success) {
          setApiAllocations(response.allocations || []);
        }
      } catch (error) {
        setAllocationsError(
          error instanceof Error ? error.message : "Failed to load allocations"
        );
      } finally {
        setAllocationsLoading(false);
      }
    };

    fetchAllocations();
  }, []);

  const totalStock = inventory.reduce((sum, item) => sum + item.total, 0);

  const reservedStock = inventory.reduce(
    (sum, item) => sum + item.reserved,
    0
  );

  const availableStock = inventory.reduce(
    (sum, item) => sum + item.total - item.reserved - item.dispatched,
    0
  );

  const lowStock = inventory.filter(
    (item) => item.total - item.reserved - item.dispatched <= 5
  ).length;

  const reservedAllocations = apiAllocations.filter(
    (item) => item.status === "reserved"
  ).length;

  const activeAllocations = apiAllocations.filter((item) =>
    ["reserved", "picked_up", "in_transit"].includes(item.status)
  ).length;

  const filteredInventory = inventory.filter((item) =>
    `${item.name} ${item.category} ${item.location}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  // All selected allocations must belong to the same shelter.
  const selectedShelterId = apiAllocations.find((allocation) =>
    selectedAllocationIds.includes(allocation.allocation_id)
  )?.shelter_id;

  function toggleAllocationSelection(
    allocation: ApiAllocation,
    checked: boolean
  ) {
    setDeliveryError("");
    setSuccess("");

    if (allocation.status !== "reserved") return;

    setSelectedAllocationIds((previous) => {
      if (checked) {
        if (
          previous.length > 0 &&
          allocation.shelter_id !== selectedShelterId
        ) {
          return previous;
        }

        return previous.includes(allocation.allocation_id)
          ? previous
          : [...previous, allocation.allocation_id];
      }

      return previous.filter((id) => id !== allocation.allocation_id);
    });
  }

  async function handleCreateDelivery() {
    if (selectedAllocationIds.length === 0 || isCreatingDelivery) return;

    setIsCreatingDelivery(true);
    setDeliveryError("");
    setSuccess("");

    try {
      const response = await createDelivery(selectedAllocationIds);

      setSuccess(
        response.message ||
          `Delivery ${response.delivery.delivery_id} created successfully.`
      );

      setSelectedAllocationIds([]);

      const allocationsResponse = await getAllocations();

      if (allocationsResponse.success) {
        setApiAllocations(allocationsResponse.allocations || []);
      }
    } catch (error) {
      setDeliveryError(
        error instanceof Error ? error.message : "Failed to create delivery."
      );
    } finally {
      setIsCreatingDelivery(false);
    }
  }

  function resetStockLocation() {
    setStockAddress("");
    setStockLatitude(null);
    setStockLongitude(null);
    setStockLocationConfirmed(false);
  }

  function openStockForm() {
    setSuccess("");
    setShowStockForm(true);
  }

  async function addStock(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (isAddingStock) return;

    setSuccess("");

    const quantity = Number(stockQuantity);

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setSuccess("Please enter a valid whole-number stock quantity.");
      return;
    }

    if (
      !stockAddress.trim() ||
      stockLatitude === null ||
      stockLongitude === null ||
      !stockLocationConfirmed
    ) {
      setSuccess(
        "Please select an address, confirm the map location, and verify the marker."
      );
      return;
    }

    if (
      !Number.isFinite(stockLatitude) ||
      stockLatitude < -90 ||
      stockLatitude > 90 ||
      !Number.isFinite(stockLongitude) ||
      stockLongitude < -180 ||
      stockLongitude > 180
    ) {
      setSuccess("Please select a valid location on the map.");
      return;
    }

    setIsAddingStock(true);

    try {
      const response = await addInventoryItem({
        item_name: stockName,
        category: stockCategory.trim(),
        quantity,
        condition: stockCondition.toLowerCase() as "new" | "good" | "used",
        address: stockAddress.trim(),
        latitude: stockLatitude,
        longitude: stockLongitude,
      });

      const newItem: InventoryItem = {
        id: response.inventory.inventory_id,
        name: response.inventory.item_name,
        category: response.inventory.category,
        total: response.inventory.quantity,
        reserved: response.inventory.allocated_quantity,
        dispatched: response.inventory.dispatched_quantity,
        condition: (
          response.inventory.condition.charAt(0).toUpperCase() +
          response.inventory.condition.slice(1)
        ) as StockCondition,
        location: response.inventory.address || stockAddress.trim(),
      };

      setInventory((previous) => [newItem, ...previous]);

      setShowStockForm(false);
      setSuccess(`${quantity} units of ${stockName} added successfully.`);
      setStockQuantity("50");
      resetStockLocation();
    } catch (error) {
      setSuccess(
        error instanceof Error
          ? error.message
          : "Failed to add inventory. Please try again."
      );
    } finally {
      setIsAddingStock(false);
    }
  }

  async function createAllocation(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSuccess("");
    setAllocationError("");

    const quantity = Number(allocationQuantity);

    if (!selectedMatch || !selectedInventoryId) {
      setAllocationError("Please select a shelter request and inventory item.");
      return;
    }

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setAllocationError("Please enter a valid whole-number quantity.");
      return;
    }

    if (quantity > selectedMatch.requested_quantity) {
      setAllocationError(
        `Only ${selectedMatch.requested_quantity} units are still required by this shelter.`
      );
      return;
    }

    const selectedInventory = inventory.find(
      (item) => item.id === selectedInventoryId
    );

    if (!selectedInventory) {
      setAllocationError("Selected inventory item could not be found.");
      return;
    }

    const availableQuantity =
      selectedInventory.total -
      selectedInventory.reserved -
      selectedInventory.dispatched;

    if (quantity > availableQuantity) {
      setAllocationError(
        `Only ${availableQuantity} units are currently available.`
      );
      return;
    }

    try {
      const response = await createAllocationApi({
        request_id: selectedMatch.request.request_id,
        inventory_id: selectedInventoryId,
        quantity,
      });

      if (response.success) {
        const [allocationsResponse, inventoryResponse] = await Promise.all([
          getAllocations(),
          getInventory(),
        ]);

        if (allocationsResponse.success) {
          setApiAllocations(allocationsResponse.allocations || []);
        }

        setInventory(
          inventoryResponse.inventory.map((item: ApiInventoryItem) => ({
            id: item.inventory_id,
            name: item.item_name,
            category: item.category,
            total: item.quantity,
            reserved: item.allocated_quantity,
            dispatched: item.dispatched_quantity,
            condition: (
              item.condition.charAt(0).toUpperCase() +
              item.condition.slice(1)
            ) as StockCondition,
            location: item.address || "Centre location",
          }))
        );

        setShowAllocationForm(false);
        setAllocationQuantity("10");
        setSelectedMatch(null);
        setSelectedInventoryId("");
        setSuccess("Inventory allocated successfully.");
      }
    } catch (error) {
      setAllocationError(
        error instanceof Error ? error.message : "Failed to create allocation."
      );
    }
  }

  async function handleCancelAllocation(allocationId: string) {
    setSuccess("");
    setDeliveryError("");

    try {
      const response = await cancelAllocation(allocationId);

      if (response.success) {
        const [allocationsResponse, inventoryResponse] = await Promise.all([
          getAllocations(),
          getInventory(),
        ]);

        if (allocationsResponse.success) {
          setApiAllocations(allocationsResponse.allocations || []);
        }

        setSelectedAllocationIds((previous) =>
          previous.filter((id) => id !== allocationId)
        );

        setInventory(
          inventoryResponse.inventory.map((item: ApiInventoryItem) => ({
            id: item.inventory_id,
            name: item.item_name,
            category: item.category,
            total: item.quantity,
            reserved: item.allocated_quantity,
            dispatched: item.dispatched_quantity,
            condition: (
              item.condition.charAt(0).toUpperCase() +
              item.condition.slice(1)
            ) as StockCondition,
            location: item.address || "Centre location",
          }))
        );

        setSuccess("Allocation cancelled and inventory released.");
      }
    } catch (error) {
      setSuccess(
        error instanceof Error ? error.message : "Failed to cancel allocation."
      );
    }
  }

  return (
    <ProtectedRoute allowedRoles={[USER_ROLES.COLLECTION_CENTRE]}>
      <main className="min-h-screen bg-[#F5F3EE] text-slate-800">
        {/* Mobile Header */}
        <div className="flex items-center justify-between border-b bg-white px-5 py-4 lg:hidden">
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
        </div>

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
                <h1 className="font-bold text-[#172B4D]">WarmConnect</h1>
                <p className="text-xs text-slate-500">Winter Relief Network</p>
              </div>
            </div>

            <div className="px-4 py-6">
              <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                Collection Centre
              </p>

              <nav className="space-y-1">
                <Link
                  href="/collection-centre"
                  className="flex items-center gap-3 rounded-lg bg-orange-50 px-3 py-3 font-semibold text-[#172B4D]"
                >
                  <LayoutDashboard size={19} />
                  Overview
                </Link>

                <a
                  href="#inventory"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <Boxes size={19} />
                  Inventory
                </a>

                <button
                  onClick={() => {
                    openStockForm();
                    setMobileMenu(false);
                  }}
                  className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <Plus size={19} />
                  Add Stock
                </button>

                <a
                  href="#allocations"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <ClipboardList size={19} />
                  Allocations
                </a>
              </nav>
            </div>

            <div className="absolute bottom-0 w-full border-t p-4">
              <div className="mb-3 rounded-xl bg-slate-50 p-3">
                <p className="text-sm font-semibold text-[#172B4D]">
                  Collection Centre
                </p>
                <p className="text-xs text-slate-500">Inventory Workspace</p>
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
                  Collection Centre Workspace
                </p>
                <h2 className="text-lg font-bold text-[#172B4D]">
                  Inventory & Resource Operations
                </h2>
              </div>

              <button
                onClick={openStockForm}
                className="flex items-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932]"
              >
                <Plus size={18} />
                Add Stock
              </button>
            </header>

            <div className="mx-auto max-w-7xl space-y-8 p-5 md:p-8">
              {/* Welcome Banner */}
              <div className="flex flex-col justify-between gap-5 rounded-2xl bg-[#172B4D] p-7 text-white md:flex-row md:items-center">
                <div>
                  <p className="text-sm text-slate-300">
                    Supply & Resource Operations
                  </p>
                  <h1 className="mt-2 text-2xl font-bold md:text-3xl">
                    Collection Centre Dashboard
                  </h1>
                  <p className="mt-2 max-w-xl text-sm leading-6 text-slate-300">
                    Manage relief inventory, monitor shortages and coordinate
                    resource allocations to shelters.
                  </p>
                </div>

                <button
                  onClick={openStockForm}
                  className="flex shrink-0 items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932]"
                >
                  <Plus size={18} />
                  Add Inventory
                </button>
              </div>

              {success && (
                <div
                  role="status"
                  className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-700"
                >
                  {success}
                </div>
              )}

              {/* KPI Cards */}
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Total Stock</p>
                    <Package className="text-[#E98B45]" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {totalStock.toLocaleString()}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Units in inventory
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Available Stock</p>
                    <Boxes className="text-green-500" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {availableStock.toLocaleString()}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Not currently reserved
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Reserved Stock</p>
                    <Truck className="text-purple-500" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {reservedStock.toLocaleString()}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Held for allocations
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Low Stock Items</p>
                    <AlertTriangle className="text-red-500" size={21} />
                  </div>
                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {lowStock}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Need replenishment review
                  </p>
                </div>
              </div>

              {/* Stock Alert */}
              <div className="flex gap-4 rounded-xl border border-red-100 bg-white p-6 shadow-sm">
                <div className="rounded-xl bg-red-50 p-3 text-red-600">
                  <AlertTriangle size={24} />
                </div>
                <div>
                  <h2 className="font-bold text-[#172B4D]">Inventory Alert</h2>
                  <p className="mt-1 text-sm text-slate-500">
                    {lowStock > 0
                      ? `${lowStock} inventory items currently have 5 or fewer units available. Review replenishment needs.`
                      : "No inventory items currently meet the low-stock threshold."}
                  </p>
                </div>
              </div>

              {/* Smart Matching */}
              <div
                id="matching"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="border-b p-6">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="text-[#E98B45]" size={21} />
                    <h2 className="font-bold text-[#172B4D]">Smart Matching</h2>
                  </div>
                  <p className="mt-1 text-sm text-slate-500">
                    Shelter requests matched against your available inventory.
                  </p>
                </div>

                {matchesLoading && (
                  <p className="p-8 text-center text-sm text-slate-500">
                    Finding suitable inventory matches...
                  </p>
                )}

                {matchesError && (
                  <p className="p-8 text-center text-sm text-red-600">
                    Failed to load matching results: {matchesError}
                  </p>
                )}

                {!matchesLoading && !matchesError && (
                  <>
                    {matches.length === 0 ? (
                      <p className="p-8 text-center text-sm text-slate-500">
                        No pending shelter requests available for matching.
                      </p>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full min-w-[750px] text-left text-sm">
                          <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                            <tr>
                              <th className="px-6 py-4">Request</th>
                              <th className="px-6 py-4">Item</th>
                              <th className="px-6 py-4">Requested</th>
                              <th className="px-6 py-4">Available</th>
                              <th className="px-6 py-4">Urgency</th>
                              <th className="px-6 py-4">Match Status</th>
                            </tr>
                          </thead>

                          <tbody className="divide-y divide-slate-100">
                            {matches.map((match) => (
                              <tr
                                key={match.request.request_id}
                                className="hover:bg-slate-50"
                              >
                                <td className="px-6 py-4">
                                  <p className="font-semibold text-[#172B4D]">
                                    {match.request.request_id}
                                  </p>
                                  <p className="mt-1 text-xs text-slate-400">
                                    Shelter: {match.request.shelter_id}
                                  </p>
                                </td>

                                <td className="px-6 py-4">
                                  <p className="font-medium text-slate-700">
                                    {match.request.item_name}
                                  </p>
                                  <p className="mt-1 text-xs text-slate-500">
                                    {match.request.category}
                                  </p>
                                </td>

                                <td className="px-6 py-4 text-slate-600">
                                  {match.requested_quantity}
                                </td>

                                <td className="px-6 py-4 font-semibold text-slate-700">
                                  {match.available_quantity}
                                </td>

                                <td className="px-6 py-4">
                                  <span
                                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                      match.request.urgency === "critical"
                                        ? "bg-red-100 text-red-700"
                                        : match.request.urgency === "high"
                                        ? "bg-orange-100 text-orange-700"
                                        : match.request.urgency === "normal"
                                        ? "bg-blue-50 text-blue-700"
                                        : "bg-slate-100 text-slate-600"
                                    }`}
                                  >
                                    {match.request.urgency}
                                  </span>
                                </td>

                                <td className="px-6 py-4">
                                  <span
                                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                      match.match_status === "full"
                                        ? "bg-green-100 text-green-700"
                                        : match.match_status === "partial"
                                        ? "bg-amber-100 text-amber-700"
                                        : "bg-red-100 text-red-700"
                                    }`}
                                  >
                                    {match.match_status.charAt(0).toUpperCase() +
                                      match.match_status.slice(1)}
                                  </span>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}

                    <div className="border-t px-6 py-4 text-xs text-slate-400">
                      {matches.length} pending requests evaluated · Suggestions only
                    </div>
                  </>
                )}
              </div>

              {/* Inventory Table */}
              <div
                id="inventory"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-col justify-between gap-4 border-b p-6 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="font-bold text-[#172B4D]">
                      Inventory Management
                    </h2>
                    <p className="mt-1 text-sm text-slate-500">
                      Track quantities, reservations and stock locations.
                    </p>
                  </div>

                  <div className="relative">
                    <Search
                      size={17}
                      className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                    <input
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder="Search inventory..."
                      className="rounded-lg border border-slate-200 py-2 pl-9 pr-4 text-sm outline-none focus:border-[#E98B45]"
                    />
                  </div>
                </div>

                {inventoryLoading && (
                  <p className="p-8 text-center text-sm text-slate-500">
                    Loading inventory...
                  </p>
                )}

                {inventoryError && (
                  <p className="p-8 text-center text-sm text-red-600">
                    Failed to load inventory: {inventoryError}
                  </p>
                )}

                <div className="overflow-x-auto">
                  <table className="w-full min-w-[700px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="px-6 py-4">Inventory / Item</th>
                        <th className="px-6 py-4">Category</th>
                        <th className="px-6 py-4">Total</th>
                        <th className="px-6 py-4">Reserved</th>
                        <th className="px-6 py-4">Available</th>
                        <th className="px-6 py-4">Condition</th>
                        <th className="px-6 py-4">Location</th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-slate-100">
                      {filteredInventory.map((item) => {
                        const available =
                          item.total - item.reserved - item.dispatched;

                        return (
                          <tr key={item.id} className="hover:bg-slate-50">
                            <td className="px-6 py-4">
                              <p className="font-semibold text-[#172B4D]">
                                {item.id}
                              </p>
                              <p className="mt-1 text-slate-500">{item.name}</p>
                            </td>
                            <td className="px-6 py-4 text-slate-600">
                              {item.category}
                            </td>
                            <td className="px-6 py-4 text-slate-600">
                              {item.total}
                            </td>
                            <td className="px-6 py-4 text-slate-600">
                              {item.reserved}
                            </td>
                            <td className="px-6 py-4">
                              <span
                                className={`font-semibold ${
                                  available <= 5
                                    ? "text-red-600"
                                    : "text-green-700"
                                }`}
                              >
                                {available}
                              </span>
                            </td>
                            <td className="px-6 py-4">
                              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-600">
                                {item.condition}
                              </span>
                            </td>
                            <td className="px-6 py-4 text-slate-500">
                              <div className="flex items-center gap-2">
                                <Warehouse size={15} />
                                {item.location}
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {!inventoryLoading &&
                  !inventoryError &&
                  filteredInventory.length === 0 && (
                    <p className="p-8 text-center text-sm text-slate-500">
                      No inventory items match your search.
                    </p>
                  )}

                <div className="flex items-center justify-between border-t px-6 py-4 text-xs text-slate-400">
                  <span>{filteredInventory.length} inventory items shown</span>
                  <span>Inventory and allocations connected</span>
                </div>
              </div>

              {/* Allocations */}
              <div
                id="allocations"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-col justify-between gap-3 border-b p-6 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="font-bold text-[#172B4D]">
                      Resource Allocations
                    </h2>
                    <p className="mt-1 text-sm text-slate-500">
                      Review shelter requests, select compatible reservations and create deliveries.
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={handleCreateDelivery}
                      disabled={
                        selectedAllocationIds.length === 0 ||
                        isCreatingDelivery
                      }
                      className="flex items-center justify-center gap-2 rounded-lg bg-[#172B4D] px-4 py-2 text-sm font-semibold text-white hover:bg-[#243d65] disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <Truck size={16} />
                      {isCreatingDelivery
                        ? "Creating Delivery..."
                        : `Create Delivery (${selectedAllocationIds.length})`}
                    </button>

                    <button
                      type="button"
                      onClick={() => setShowAllocationForm(true)}
                      className="flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold text-[#172B4D] hover:border-[#E98B45]"
                    >
                      <Plus size={16} />
                      Propose Allocation
                    </button>
                  </div>
                </div>

                <div className="border-b bg-blue-50/60 px-6 py-3 text-sm text-blue-800">
                  Select reserved allocations for the same shelter to group them into one delivery. The backend will verify that their destination locations match.
                </div>

                {deliveryError && (
                  <div
                    role="alert"
                    className="mx-6 mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"
                  >
                    {deliveryError}
                  </div>
                )}

                {allocationsLoading && (
                  <p className="p-8 text-center text-sm text-slate-500">
                    Loading allocations...
                  </p>
                )}

                {allocationsError && (
                  <p className="p-8 text-center text-sm text-red-600">
                    Failed to load allocations: {allocationsError}
                  </p>
                )}

                {!allocationsLoading && !allocationsError && (
                  <>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[750px] text-left text-sm">
                        <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                          <tr>
                            <th className="px-6 py-4">Select</th>
                            <th className="px-6 py-4">Allocation / Shelter</th>
                            <th className="px-6 py-4">Item</th>
                            <th className="px-6 py-4">Quantity</th>
                            <th className="px-6 py-4">Status</th>
                            <th className="px-6 py-4">Date</th>
                            <th className="px-6 py-4">Action</th>
                          </tr>
                        </thead>

                        <tbody className="divide-y divide-slate-100">
                          {apiAllocations.map((allocation) => {
                            const isSelected = selectedAllocationIds.includes(
                              allocation.allocation_id
                            );

                            const isReserved = allocation.status === "reserved";

                            const belongsToDifferentShelter =
                              selectedShelterId !== undefined &&
                              allocation.shelter_id !== selectedShelterId;

                            return (
                              <tr
                                key={allocation.allocation_id}
                                className={`hover:bg-slate-50 ${
                                  isSelected ? "bg-blue-50/50" : ""
                                }`}
                              >
                                <td className="px-6 py-4">
                                  {isReserved ? (
                                    <input
                                      type="checkbox"
                                      checked={isSelected}
                                      disabled={
                                        isCreatingDelivery ||
                                        (!isSelected &&
                                          belongsToDifferentShelter)
                                      }
                                      onChange={(event) =>
                                        toggleAllocationSelection(
                                          allocation,
                                          event.target.checked
                                        )
                                      }
                                      aria-label={`Select allocation ${allocation.allocation_id}`}
                                      className="h-4 w-4 cursor-pointer rounded border-slate-300 accent-[#172B4D] disabled:cursor-not-allowed disabled:opacity-40"
                                    />
                                  ) : (
                                    <span className="text-slate-300">—</span>
                                  )}
                                </td>

                                <td className="px-6 py-4">
                                  <p className="font-semibold text-[#172B4D]">
                                    {allocation.allocation_id}
                                  </p>
                                  <p className="mt-1 text-slate-500">
                                    Shelter: {allocation.shelter_id}
                                  </p>
                                </td>

                                <td className="px-6 py-4 text-slate-600">
                                  {allocation.item_name}
                                </td>

                                <td className="px-6 py-4 text-slate-600">
                                  {allocation.quantity}
                                </td>

                                <td className="px-6 py-4">
                                  <span
                                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                      allocation.status === "reserved"
                                        ? "bg-amber-50 text-amber-700"
                                        : allocation.status === "picked_up"
                                        ? "bg-blue-50 text-blue-700"
                                        : allocation.status === "in_transit"
                                        ? "bg-purple-50 text-purple-700"
                                        : allocation.status === "delivered"
                                        ? "bg-green-50 text-green-700"
                                        : "bg-red-50 text-red-700"
                                    }`}
                                  >
                                    {allocation.status.replace(/_/g, " ")}
                                  </span>
                                </td>

                                <td className="px-6 py-4 text-slate-500">
                                  {new Date(
                                    allocation.created_at
                                  ).toLocaleDateString()}
                                </td>

                                <td className="px-6 py-4">
                                  {isReserved ? (
                                    <button
                                      type="button"
                                      onClick={() => {
                                        if (
                                          window.confirm(
                                            "Are you sure you want to cancel this allocation?"
                                          )
                                        ) {
                                          handleCancelAllocation(
                                            allocation.allocation_id
                                          );
                                        }
                                      }}
                                      disabled={isCreatingDelivery}
                                      className="rounded-lg bg-red-50 px-3 py-2 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-50"
                                    >
                                      Cancel
                                    </button>
                                  ) : (
                                    <span className="text-xs text-slate-400">
                                      —
                                    </span>
                                  )}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>

                      {apiAllocations.length === 0 && (
                        <p className="p-8 text-center text-sm text-slate-500">
                          No allocations have been created yet.
                        </p>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 border-t px-6 py-4 text-xs text-slate-400">
                      <span>{apiAllocations.length} allocations</span>
                      <span>
                        {reservedAllocations} reserved · {activeAllocations} active
                      </span>
                    </div>
                  </>
                )}
              </div>

              {/* Delivery Tracking */}
              <DeliveryTrackingPanel
                title="Delivery Tracking"
                description="Track deliveries leaving your collection centre and monitor their progress."
              />

              {/* Responsible Stock Management */}
              <div className="flex gap-4 rounded-xl border border-orange-100 bg-orange-50 p-5">
                <ShieldCheck className="shrink-0 text-[#E98B45]" size={24} />
                <div>
                  <h3 className="font-semibold text-[#172B4D]">
                    Accountable Inventory Management
                  </h3>
                  <p className="mt-1 text-sm leading-6 text-slate-600">
                    Keep stock quantities and condition accurate. Allocations
                    automatically reserve available inventory. Volunteers update
                    delivery progress after collecting allocated resources.
                  </p>
                </div>
              </div>
            </div>
          </section>
        </div>

        {/* Add Stock Modal */}
        {showStockForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-slate-900/50 p-4">
            <div className="my-auto w-full max-w-3xl rounded-2xl bg-white shadow-2xl">
              <div className="flex items-center justify-between border-b px-6 py-5">
                <div>
                  <h2 className="text-xl font-bold text-[#172B4D]">
                    Add Inventory Stock
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Record incoming winter relief resources and their storage location.
                  </p>
                </div>
                <button
                  onClick={() => setShowStockForm(false)}
                  disabled={isAddingStock}
                  aria-label="Close stock form"
                  className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 disabled:opacity-50"
                >
                  <X size={21} />
                </button>
              </div>

              <form onSubmit={addStock} className="space-y-5 p-6">
                <div className="grid gap-5 sm:grid-cols-2">
                  <div>
                    <label className="mb-2 block text-sm font-medium">
                      Item name
                    </label>
                    <select
                      value={stockName}
                      onChange={(e) => {
                        setStockName(e.target.value);
                        setStockCategory(
                          e.target.value === "Blankets"
                            ? "Winter Bedding"
                            : "Winter Relief"
                        );
                      }}
                      className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                    >
                      <option>Blankets</option>
                      <option>Winter Jackets</option>
                      <option>Warm Clothing</option>
                      <option>Socks</option>
                      <option>Gloves</option>
                      <option>Winter Kits</option>
                    </select>
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">
                      Category
                    </label>
                    <input
                      value={stockCategory}
                      onChange={(e) => setStockCategory(e.target.value)}
                      required
                      className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">
                      Quantity received
                    </label>
                    <input
                      type="number"
                      min="1"
                      step="1"
                      required
                      value={stockQuantity}
                      onChange={(e) => setStockQuantity(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">
                      Condition
                    </label>
                    <select
                      value={stockCondition}
                      onChange={(e) =>
                        setStockCondition(e.target.value as StockCondition)
                      }
                      className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                    >
                      <option value="New">New</option>
                      <option value="Good">Good</option>
                      <option value="Used">Used</option>
                    </select>
                  </div>
                </div>

                <div className="border-t border-slate-100 pt-5">
                  <div className="mb-4">
                    <h3 className="flex items-center gap-2 font-semibold text-[#172B4D]">
                      <MapPin size={18} className="text-[#E98B45]" />
                      Inventory Storage Location
                    </h3>
                    <p className="mt-1 text-sm text-slate-500">
                      Enter the storage address and pinpoint its exact location on the map.
                    </p>
                  </div>

                  <OrganizationLocationPicker
                    address={stockAddress}
                    onAddressChange={(address) => {
                      setStockAddress(address);
                      setStockLocationConfirmed(false);
                    }}
                    latitude={stockLatitude}
                    longitude={stockLongitude}
                    onLocationChange={(latitude, longitude) => {
                      setStockLatitude(latitude);
                      setStockLongitude(longitude);
                      setStockLocationConfirmed(false);
                    }}
                    locationConfirmed={stockLocationConfirmed}
                    onConfirmationChange={setStockLocationConfirmed}
                    addressLabel="Storage Address"
                    addressPlaceholder="Enter the address of the warehouse or storage location"
                    mapLabel="Pinpoint Storage Location"
                    confirmationLabel="I confirm that this address and map marker represent the actual inventory storage location."
                  />

                  {stockLatitude !== null && stockLongitude !== null && (
                    <div className="mt-3 rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
                      <p>
                        <strong>Latitude:</strong> {stockLatitude}
                      </p>
                      <p className="mt-1">
                        <strong>Longitude:</strong> {stockLongitude}
                      </p>
                    </div>
                  )}
                </div>

                <div className="flex flex-col-reverse gap-3 border-t pt-5 sm:flex-row sm:justify-end">
                  <button
                    type="button"
                    disabled={isAddingStock}
                    onClick={() => setShowStockForm(false)}
                    className="rounded-lg border border-slate-200 px-5 py-3 font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isAddingStock}
                    className="flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932] disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {isAddingStock ? "Saving..." : "Add Stock"}
                    {!isAddingStock && <ArrowRight size={18} />}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Propose Allocation Modal */}
        {showAllocationForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-slate-900/50 p-4">
            <div className="my-auto w-full max-w-xl rounded-2xl bg-white shadow-2xl">
              <div className="flex items-center justify-between border-b px-6 py-5">
                <div>
                  <h2 className="text-xl font-bold text-[#172B4D]">
                    Propose Allocation
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Reserve suitable stock for a shelter need.
                  </p>
                </div>
                <button
                  onClick={() => setShowAllocationForm(false)}
                  aria-label="Close allocation form"
                  className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
                >
                  <X size={21} />
                </button>
              </div>

              <form onSubmit={createAllocation} className="space-y-5 p-6">
                <div>
                  <label className="mb-2 block text-sm font-medium">
                    Shelter Request
                  </label>
                  <select
                    value={selectedMatch?.request.request_id || ""}
                    onChange={(e) => {
                      const match = matches.find(
                        (item) => item.request.request_id === e.target.value
                      );

                      setSelectedMatch(match || null);
                      setSelectedInventoryId("");
                      setAllocationError("");
                    }}
                    required
                    className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                  >
                    <option value="">Select a shelter request</option>
                    {matches
                      .filter((match) => match.match_status !== "unavailable")
                      .map((match) => (
                        <option
                          key={match.request.request_id}
                          value={match.request.request_id}
                        >
                          {match.request.item_name} — Shelter:{" "}
                          {match.request.shelter_id}
                        </option>
                      ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">
                    Inventory Item
                  </label>
                  <select
                    value={selectedInventoryId}
                    onChange={(e) => setSelectedInventoryId(e.target.value)}
                    required
                    disabled={!selectedMatch}
                    className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] disabled:bg-slate-100"
                  >
                    <option value="">Select matching inventory</option>
                    {inventory
                      .filter(
                        (item) =>
                          selectedMatch &&
                          item.name.toLowerCase() ===
                            selectedMatch.request.item_name.toLowerCase() &&
                          item.category.toLowerCase() ===
                            selectedMatch.request.category.toLowerCase() &&
                          item.total - item.reserved - item.dispatched > 0
                      )
                      .map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.name} —{" "}
                          {item.total - item.reserved - item.dispatched} available
                        </option>
                      ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">
                    Quantity
                  </label>
                  <input
                    type="number"
                    min="1"
                    max={
                      selectedInventoryId
                        ? (inventory.find(
                            (item) => item.id === selectedInventoryId
                          )?.total || 0) -
                          (inventory.find(
                            (item) => item.id === selectedInventoryId
                          )?.reserved || 0) -
                          (inventory.find(
                            (item) => item.id === selectedInventoryId
                          )?.dispatched || 0)
                        : undefined
                    }
                    required
                    value={allocationQuantity}
                    onChange={(e) => setAllocationQuantity(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                  />
                </div>

                {selectedMatch && (
                  <div className="rounded-lg bg-blue-50 p-4 text-sm text-blue-700">
                    <p>
                      <strong>Request urgency:</strong>{" "}
                      {selectedMatch.request.urgency}
                    </p>
                    <p className="mt-1">
                      <strong>Requested quantity:</strong>{" "}
                      {selectedMatch.requested_quantity}
                    </p>
                    <p className="mt-1">
                      <strong>Available quantity:</strong>{" "}
                      {selectedMatch.available_quantity}
                    </p>
                  </div>
                )}

                <div className="rounded-lg bg-blue-50 p-4 text-sm text-blue-700">
                  Available inventory will be checked and reserved automatically
                  when the allocation is created. New allocations start with
                  Reserved status.
                </div>

                {allocationError && (
                  <div className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                    {allocationError}
                  </div>
                )}

                <div className="flex flex-col-reverse gap-3 border-t pt-5 sm:flex-row sm:justify-end">
                  <button
                    type="button"
                    onClick={() => setShowAllocationForm(false)}
                    className="rounded-lg border border-slate-200 px-5 py-3 font-semibold text-slate-600 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932]"
                  >
                    Propose Allocation
                    <ArrowRight size={18} />
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </main>
    </ProtectedRoute>
  );
}
