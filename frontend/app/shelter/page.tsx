
"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";

import {
  ShieldCheck,
  LayoutDashboard,
  ClipboardList,
  Plus,
  Truck,
  Clock,
  CheckCircle2,
  AlertTriangle,
  MapPin,
  LogOut,
  ArrowRight,
  X,
  Menu,
  Boxes,
  FileCheck,
  RefreshCw,
} from "lucide-react";

import ProtectedRoute from "../../components/auth/protected-route";
import DeliveryTrackingPanel from "../../components/deliveries/DeliveryTrackingPanel";
import { USER_ROLES } from "../../src/lib/auth/roles";
import { useAuth } from "../../src/lib/auth/auth-context";

import {
  getShelterRequests,
  createShelterRequest,
  getApprovedReports,
  createRequestFromReport,
  ShelterRequest as ApiShelterRequest,
  ApprovedReport,
  RequestUrgency,
} from "../../src/services/shelter/shelter.service";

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

type RequestStatus = "Open" | "Fulfilled";
type Urgency = "Normal" | "Urgent";

type ShelterRequest = {
  id: string;
  item: string;
  category: string;
  quantity: number;
  allocated: number;
  delivered: number;
  urgency: Urgency;
  status: RequestStatus;
  createdAt: string;
  sourceReportId?: string | null;
  address: string;
};

function mapRequest(request: ApiShelterRequest): ShelterRequest {
  return {
    id: request.request_id,
    item: request.item_name,
    category: request.category,
    quantity: request.quantity,
    allocated: request.allocated_quantity,
    delivered: request.fulfilled_quantity,
    urgency:
      request.urgency === "high" || request.urgency === "critical"
        ? "Urgent"
        : "Normal",
    status: request.status === "fulfilled" ? "Fulfilled" : "Open",
    createdAt: request.created_at,
    sourceReportId: request.source_report_id,
    address: request.address,
  };
}

function mapUrgency(urgency: string): RequestUrgency {
  const value = urgency.toLowerCase();

  if (
    value === "low" ||
    value === "normal" ||
    value === "medium" ||
    value === "high" ||
    value === "critical"
  ) {
    return value as RequestUrgency;
  }

  return "normal";
}

export default function ShelterDashboard() {
  const { user, logout } = useAuth();

  const [requests, setRequests] = useState<ShelterRequest[]>([]);
  const [approvedReports, setApprovedReports] = useState<ApprovedReport[]>([]);

  const [loadingRequests, setLoadingRequests] = useState(true);
  const [loadingReports, setLoadingReports] = useState(true);
  const [requestError, setRequestError] = useState("");
  const [reportError, setReportError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [selectedReport, setSelectedReport] = useState<ApprovedReport | null>(
    null
  );

  const [mobileMenu, setMobileMenu] = useState(false);
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [locationError, setLocationError] = useState("");

  const [item, setItem] = useState("Blankets");
  const [category, setCategory] = useState("Winter Bedding");
  const [quantity, setQuantity] = useState("20");
  const [urgency, setUrgency] = useState<Urgency>("Normal");

  const [address, setAddress] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [locationConfirmed, setLocationConfirmed] = useState(false);

  const [reportItem, setReportItem] = useState("Blankets");
  const [reportQuantity, setReportQuantity] = useState("20");

  async function loadRequests() {
    try {
      setRequestError("");
      const response = await getShelterRequests();
      setRequests(response.requests.map(mapRequest));
    } catch (error) {
      console.error("Failed to load shelter requests:", error);
      setRequestError("Unable to load your requests. Please try again.");
    } finally {
      setLoadingRequests(false);
    }
  }

  async function loadApprovedReports() {
    try {
      setReportError("");
      const response = await getApprovedReports();
      setApprovedReports(response.reports ?? []);
    } catch (error) {
      console.error("Failed to load approved reports:", error);
      setReportError(
        error instanceof Error
          ? error.message
          : "Unable to load approved reports."
      );
    } finally {
      setLoadingReports(false);
    }
  }

  useEffect(() => {
    loadRequests();
    loadApprovedReports();
  }, []);

  const pending = requests.filter(
    (r) => r.status === "Open" && r.allocated === 0 && r.delivered === 0
  ).length;

  const inProgress = requests.filter(
    (r) => r.status === "Open" && (r.allocated > 0 || r.delivered > 0)
  ).length;

  const delivered = requests.filter(
    (r) => r.status === "Fulfilled"
  ).length;

  const urgent = requests.filter(
    (r) => r.urgency === "Urgent" && r.status === "Open"
  ).length;

  const convertedReportIds = new Set(
    requests
      .map((request) => request.sourceReportId)
      .filter((id): id is string => Boolean(id))
  );

  const availableReports = approvedReports.filter(
    (report) => !convertedReportIds.has(report.report_id)
  );

  function resetRequestForm() {
    setItem("Blankets");
    setCategory("Winter Bedding");
    setQuantity("20");
    setUrgency("Normal");
    setAddress("");
    setLatitude("");
    setLongitude("");
    setLocationConfirmed(false);
    setLocationError("");
  }

  function openNormalRequestForm() {
    setSelectedReport(null);
    resetRequestForm();
    setSuccess("");
    setShowForm(true);
  }

  function openReportRequestForm(report: ApprovedReport) {
    setSelectedReport(report);
    setReportItem("Blankets");
    setReportQuantity("20");
    setLocationConfirmed(false);
    setLocationError("");
    setShowForm(true);
    setSuccess("");
  }

  function closeForm() {
    if (submitting) return;
    setShowForm(false);
    setSelectedReport(null);
    setLocationError("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSuccess("");
    setLocationError("");

    const requestedQuantity = Number(
      selectedReport ? reportQuantity : quantity
    );

    if (!Number.isInteger(requestedQuantity) || requestedQuantity <= 0) {
      setLocationError("Please enter a valid quantity greater than zero.");
      return;
    }

    if (selectedReport) {
      setSubmitting(true);

      try {
        await createRequestFromReport({
          report_id: selectedReport.report_id,
          item_name: reportItem.trim(),
          quantity: requestedQuantity,
        });

        setSuccess(
          `Approved report ${selectedReport.report_id} was converted into a shelter request successfully.`
        );

        setShowForm(false);
        setSelectedReport(null);

        await Promise.all([loadRequests(), loadApprovedReports()]);
      } catch (error) {
        console.error("Failed to create shelter request:", error);
        setLocationError(
          error instanceof Error
            ? error.message
            : "Failed to submit your request. Please try again."
        );
      } finally {
        setSubmitting(false);
      }

      return;
    }

    const parsedLatitude = Number(latitude);
    const parsedLongitude = Number(longitude);

    if (
      !address.trim() ||
      latitude.trim() === "" ||
      longitude.trim() === "" ||
      !Number.isFinite(parsedLatitude) ||
      !Number.isFinite(parsedLongitude) ||
      parsedLatitude < -90 ||
      parsedLatitude > 90 ||
      parsedLongitude < -180 ||
      parsedLongitude > 180 ||
      !locationConfirmed
    ) {
      setLocationError(
        "Please select and confirm the destination address and map location."
      );
      return;
    }

    setSubmitting(true);

    try {
      await createShelterRequest({
        item_name: item,
        category,
        quantity: requestedQuantity,
        urgency: urgency === "Urgent" ? "high" : "normal",
        address: address.trim(),
        latitude: parsedLatitude,
        longitude: parsedLongitude,
      });

      setSuccess("Your shelter request was submitted successfully.");

      setShowForm(false);
      setSelectedReport(null);
      resetRequestForm();

      await Promise.all([loadRequests(), loadApprovedReports()]);
    } catch (error) {
      console.error("Failed to create shelter request:", error);
      setLocationError(
        error instanceof Error
          ? error.message
          : "Failed to submit your request. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  function statusStyle(status: RequestStatus) {
    return status === "Fulfilled"
      ? "bg-green-50 text-green-700"
      : "bg-amber-50 text-amber-700";
  }

  function formatDate(date: string) {
    if (!date) return "—";

    const parsed = new Date(date);

    return Number.isNaN(parsed.getTime())
      ? "—"
      : parsed.toLocaleDateString();
  }

  return (
    <ProtectedRoute allowedRoles={[USER_ROLES.SHELTER]}>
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
                <p className="text-xs text-slate-500">
                  Winter Relief Network
                </p>
              </div>
            </div>

            <div className="px-4 py-6">
              <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                Shelter Workspace
              </p>

              <nav className="space-y-1">
                <Link
                  href="/shelter"
                  className="flex items-center gap-3 rounded-lg bg-orange-50 px-3 py-3 font-semibold text-[#172B4D]"
                >
                  <LayoutDashboard size={19} />
                  Overview
                </Link>

                <button
                  onClick={() => {
                    openNormalRequestForm();
                    setMobileMenu(false);
                  }}
                  className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <Plus size={19} />
                  Create Request
                </button>

                <a
                  href="#requests"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <ClipboardList size={19} />
                  My Requests
                </a>

                <a
                  href="#approved-reports"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <FileCheck size={19} />
                  Approved Reports
                </a>

                <a
                  href="#deliveries"
                  className="flex items-center gap-3 rounded-lg px-3 py-3 text-slate-600 hover:bg-slate-100"
                >
                  <Truck size={19} />
                  Delivery Tracking
                </a>
              </nav>
            </div>

            {/* Account and Logout */}
            <div className="absolute bottom-0 w-full border-t p-4">
              <div className="mb-3 rounded-xl bg-slate-50 p-3">
                <p className="text-sm font-semibold text-[#172B4D]">
                  {user?.name || "Shelter Account"}
                </p>
                <p className="text-xs text-slate-500">{user?.email}</p>
              </div>

              <button
                onClick={logout}
                className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-600 hover:bg-slate-100"
              >
                <LogOut size={18} />
                Sign Out
              </button>
            </div>
          </aside>

          {/* Main Content */}
          <section className="min-w-0 flex-1 lg:ml-64">
            <header className="hidden h-20 items-center justify-between border-b bg-white px-8 lg:flex">
              <div>
                <p className="text-sm text-slate-500">Shelter Workspace</p>
                <h2 className="text-lg font-bold text-[#172B4D]">
                  Shelter Overview
                </h2>
              </div>

              <button
                onClick={openNormalRequestForm}
                className="flex items-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932]"
              >
                <Plus size={18} />
                Create Request
              </button>
            </header>

            <div className="mx-auto max-w-7xl space-y-8 p-5 md:p-8">
              {/* Welcome Banner */}
              <div className="flex flex-col justify-between gap-5 rounded-2xl bg-[#172B4D] p-7 text-white md:flex-row md:items-center">
                <div>
                  <p className="text-sm text-slate-300">
                    Shelter Operations
                  </p>

                  <h1 className="mt-2 text-2xl font-bold md:text-3xl">
                    Shelter Resource Dashboard
                  </h1>

                  <p className="mt-2 max-w-xl text-sm leading-6 text-slate-300">
                    Manage your winter relief shortages, submit resource
                    requests and coordinate deliveries with relief centres.
                  </p>
                </div>

                <button
                  onClick={openNormalRequestForm}
                  className="flex shrink-0 items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932]"
                >
                  <Plus size={18} />
                  New Request
                </button>
              </div>

              {success && (
                <div
                  role="status"
                  className="rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700"
                >
                  {success}
                </div>
              )}

              {/* KPI Cards */}
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Total Requests</p>
                    <ClipboardList className="text-[#E98B45]" size={21} />
                  </div>

                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {requests.length}
                  </p>

                  <p className="mt-2 text-xs text-slate-400">
                    All resource requests
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Awaiting Review</p>
                    <Clock className="text-amber-500" size={21} />
                  </div>

                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {pending}
                  </p>

                  <p className="mt-2 text-xs text-slate-400">
                    Pending requests
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">In Progress</p>
                    <Truck className="text-purple-500" size={21} />
                  </div>

                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {inProgress}
                  </p>

                  <p className="mt-2 text-xs text-slate-400">
                    Requests with allocation or fulfilment progress
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-500">Delivered</p>
                    <CheckCircle2 className="text-green-500" size={21} />
                  </div>

                  <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                    {delivered}
                  </p>

                  <p className="mt-2 text-xs text-slate-400">
                    Completed requests
                  </p>
                </div>
              </div>

              {/* Urgent Needs & Shortage Summary */}
              <div className="grid gap-5 lg:grid-cols-2">
                <div className="rounded-xl border border-red-100 bg-white p-6 shadow-sm">
                  <div className="flex items-start gap-4">
                    <div className="rounded-xl bg-red-50 p-3 text-red-600">
                      <AlertTriangle size={24} />
                    </div>

                    <div>
                      <h2 className="font-bold text-[#172B4D]">
                        Urgent Shortages
                      </h2>

                      <p className="mt-1 text-sm text-slate-500">
                        Open requests marked as urgent.
                      </p>

                      <p className="mt-3 text-3xl font-bold text-red-600">
                        {urgent}
                      </p>

                      <p className="text-xs text-slate-400">
                        Requests requiring priority attention
                      </p>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                  <div className="flex items-start gap-4">
                    <div className="rounded-xl bg-orange-50 p-3 text-[#E98B45]">
                      <Boxes size={24} />
                    </div>

                    <div>
                      <h2 className="font-bold text-[#172B4D]">
                        Resource Coordination
                      </h2>

                      <p className="mt-2 text-sm leading-6 text-slate-500">
                        Your requests are reviewed and matched with available
                        collection centre stock. Allocations and delivery
                        progress will be tracked here.
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Approved Reports */}
              <div
                id="approved-reports"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-col justify-between gap-3 border-b p-6 sm:flex-row sm:items-center">
                  <div>
                    <div className="flex items-center gap-2">
                      <FileCheck className="text-[#E98B45]" size={21} />
                      <h2 className="font-bold text-[#172B4D]">
                        Approved Assistance Reports
                      </h2>
                    </div>

                    <p className="mt-1 text-sm text-slate-500">
                      Convert verified community assistance reports into
                      resource requests for your shelter.
                    </p>
                  </div>

                  <button
                    onClick={loadApprovedReports}
                    disabled={loadingReports}
                    className="flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold text-[#172B4D] hover:border-[#E98B45] disabled:opacity-50"
                  >
                    <RefreshCw
                      size={15}
                      className={loadingReports ? "animate-spin" : ""}
                    />
                    Refresh
                  </button>
                </div>

                <div className="divide-y divide-slate-100">
                  {loadingReports ? (
                    <div className="p-8 text-center text-sm text-slate-500">
                      Loading approved reports...
                    </div>
                  ) : reportError ? (
                    <div className="p-8 text-center">
                      <p className="text-sm text-red-600">{reportError}</p>
                      <button
                        onClick={loadApprovedReports}
                        className="mt-3 text-sm font-semibold text-[#E98B45]"
                      >
                        Try again
                      </button>
                    </div>
                  ) : approvedReports.length === 0 ? (
                    <div className="p-8 text-center">
                      <FileCheck
                        size={30}
                        className="mx-auto text-slate-300"
                      />
                      <p className="mt-3 font-semibold text-[#172B4D]">
                        No approved reports available
                      </p>
                      <p className="mt-1 text-sm text-slate-500">
                        Approved assistance reports will appear here.
                      </p>
                    </div>
                  ) : (
                    approvedReports.map((report) => {
                      const alreadyConverted = convertedReportIds.has(
                        report.report_id
                      );

                      return (
                        <div
                          key={report.report_id}
                          className="flex flex-col justify-between gap-4 p-6 lg:flex-row lg:items-center"
                        >
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-semibold text-[#172B4D]">
                                {report.report_id}
                              </span>

                              <span className="rounded-full bg-green-50 px-3 py-1 text-xs font-semibold text-green-700">
                                Approved
                              </span>

                              {alreadyConverted && (
                                <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
                                  Converted to request
                                </span>
                              )}
                            </div>

                            <p className="mt-2 text-sm font-medium text-slate-700">
                              {report.category}
                            </p>

                            <p className="mt-1 text-sm leading-6 text-slate-500">
                              {report.description}
                            </p>

                            <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-500">
                              <span className="flex items-center gap-1">
                                <MapPin size={14} />
                                {report.address}
                              </span>

                              <span>
                                Priority:{" "}
                                <span className="font-semibold capitalize">
                                  {report.urgency}
                                </span>
                              </span>

                              <span>
                                Reported: {formatDate(report.created_at)}
                              </span>
                            </div>
                          </div>

                          <div className="shrink-0">
                            <button
                              onClick={() => openReportRequestForm(report)}
                              disabled={alreadyConverted}
                              className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-4 py-3 text-sm font-semibold text-white hover:bg-[#d77932] disabled:cursor-not-allowed disabled:bg-slate-300"
                            >
                              {alreadyConverted ? (
                                <>
                                  <CheckCircle2 size={16} />
                                  Already Converted
                                </>
                              ) : (
                                <>
                                  <Plus size={16} />
                                  Create Request
                                </>
                              )}
                            </button>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>

                {!loadingReports && !reportError && (
                  <div className="border-t bg-slate-50 px-6 py-3 text-xs text-slate-500">
                    {availableReports.length} report
                    {availableReports.length === 1 ? "" : "s"} available for
                    conversion
                  </div>
                )}
              </div>

              {/* Requests Table */}
              <div
                id="requests"
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-col justify-between gap-3 border-b p-6 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="font-bold text-[#172B4D]">
                      Resource Requests
                    </h2>

                    <p className="mt-1 text-sm text-slate-500">
                      Monitor your requested items and their fulfilment status.
                    </p>
                  </div>

                  <button
                    onClick={openNormalRequestForm}
                    className="flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold text-[#172B4D] hover:border-[#E98B45]"
                  >
                    <Plus size={16} />
                    New Request
                  </button>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full min-w-[850px] text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="px-6 py-4">Request ID / Item</th>
                        <th className="px-6 py-4">Requested</th>
                        <th className="px-6 py-4">Allocated</th>
                        <th className="px-6 py-4">Fulfilled</th>
                        <th className="px-6 py-4">Urgency</th>
                        <th className="px-6 py-4">Status</th>
                        <th className="px-6 py-4">Requested On</th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-slate-100">
                      {loadingRequests ? (
                        <tr>
                          <td
                            colSpan={7}
                            className="px-6 py-10 text-center text-slate-500"
                          >
                            Loading your requests...
                          </td>
                        </tr>
                      ) : requestError ? (
                        <tr>
                          <td
                            colSpan={7}
                            className="px-6 py-10 text-center text-red-600"
                          >
                            {requestError}
                          </td>
                        </tr>
                      ) : requests.length === 0 ? (
                        <tr>
                          <td
                            colSpan={7}
                            className="px-6 py-10 text-center text-slate-500"
                          >
                            You haven't submitted any requests yet.
                          </td>
                        </tr>
                      ) : (
                        requests.map((request) => (
                          <tr key={request.id} className="hover:bg-slate-50">
                            <td className="px-6 py-4">
                              <p className="font-semibold text-[#172B4D]">
                                {request.id}
                              </p>

                              <p className="mt-1 text-slate-500">
                                {request.item}
                              </p>

                              {request.sourceReportId && (
                                <p className="mt-1 text-xs text-blue-600">
                                  From {request.sourceReportId}
                                </p>
                              )}

                              <p className="mt-1 flex items-center gap-1 text-xs text-slate-400">
                                <MapPin size={12} />
                                {request.address}
                              </p>
                            </td>

                            <td className="px-6 py-4 text-slate-600">
                              {request.quantity}
                            </td>

                            <td className="px-6 py-4 text-slate-600">
                              {request.allocated} / {request.quantity}
                            </td>

                            <td className="px-6 py-4 text-slate-600">
                              {request.delivered} / {request.quantity}
                            </td>

                            <td className="px-6 py-4">
                              {request.urgency === "Urgent" ? (
                                <span className="flex items-center gap-1 font-semibold text-red-600">
                                  <AlertTriangle size={15} />
                                  Urgent
                                </span>
                              ) : (
                                <span className="text-slate-500">Normal</span>
                              )}
                            </td>

                            <td className="px-6 py-4">
                              <span
                                className={`rounded-full px-3 py-1 text-xs font-semibold ${statusStyle(
                                  request.status
                                )}`}
                              >
                                {request.status}
                              </span>
                            </td>

                            <td className="px-6 py-4 text-slate-500">
                              {formatDate(request.createdAt)}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>

                <div className="flex items-center justify-between border-t px-6 py-4 text-xs text-slate-400">
                  <span>Showing {requests.length} requests</span>
                  <span>Live data · Shelter requests</span>
                </div>
              </div>
              {/* Delivery Tracking */}
              <DeliveryTrackingPanel
                title="Delivery Tracking"
                description="Follow allocations and deliveries for your shelter."
                enableConfirmationOTP
              />


              {/* Responsible Requesting */}
              <div className="flex gap-4 rounded-xl border border-orange-100 bg-orange-50 p-5">
                <ShieldCheck
                  className="shrink-0 text-[#E98B45]"
                  size={24}
                />

                <div>
                  <h3 className="font-semibold text-[#172B4D]">
                    Responsible Resource Requests
                  </h3>

                  <p className="mt-1 text-sm leading-6 text-slate-600">
                    Submit accurate quantities and mark a request urgent only
                    when a genuine time-sensitive shortage exists. Requests
                    created from approved reports automatically retain the
                    reported location.
                  </p>
                </div>
              </div>
            </div>
          </section>
        </div>

        {/* Create Request Modal */}
        {showForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-slate-900/50 p-4">
            <div className="my-auto w-full max-w-2xl rounded-2xl bg-white shadow-2xl">
              <div className="flex items-center justify-between border-b px-6 py-5">
                <div>
                  <h2 className="text-xl font-bold text-[#172B4D]">
                    {selectedReport
                      ? "Convert Approved Report"
                      : "Create Shelter Request"}
                  </h2>

                  <p className="mt-1 text-sm text-slate-500">
                    {selectedReport
                      ? `Create a resource request from ${selectedReport.report_id}.`
                      : "Request resources based on your shelter's current needs."}
                  </p>
                </div>

                <button
                  onClick={closeForm}
                  disabled={submitting}
                  aria-label="Close request form"
                  className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 disabled:opacity-50"
                >
                  <X size={21} />
                </button>
              </div>

              <form onSubmit={handleSubmit} className="space-y-5 p-6">
                {selectedReport ? (
                  <>
                    <div className="rounded-xl border border-blue-100 bg-blue-50 p-4">
                      <div className="flex items-center gap-2 font-semibold text-[#172B4D]">
                        <FileCheck size={18} />
                        Approved Report Details
                      </div>

                      <p className="mt-3 text-sm font-medium text-slate-700">
                        {selectedReport.report_id} ·{" "}
                        {selectedReport.category}
                      </p>

                      <p className="mt-2 text-sm leading-6 text-slate-600">
                        {selectedReport.description}
                      </p>

                      <div className="mt-3 space-y-1 text-sm text-slate-600">
                        <p className="flex items-start gap-2">
                          <MapPin size={16} className="mt-0.5 shrink-0" />
                          {selectedReport.address}
                        </p>

                        <p className="pl-6 text-xs text-slate-500">
                          Coordinates: {selectedReport.latitude},{" "}
                          {selectedReport.longitude}
                        </p>

                        <p className="pl-6 text-xs text-slate-500">
                          Report urgency: {selectedReport.urgency}
                        </p>
                      </div>
                    </div>

                    <div>
                      <label className="mb-2 block text-sm font-medium">
                        Resource item to request
                      </label>

                      <select
                        value={reportItem}
                        onChange={(e) => setReportItem(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                      >
                        <option>Blankets</option>
                        <option>Winter Jackets</option>
                        <option>Warm Clothing</option>
                        <option>Socks</option>
                        <option>Gloves</option>
                        <option>Winter Kits</option>
                        <option>Other Essential Items</option>
                      </select>
                    </div>

                    <div>
                      <label className="mb-2 block text-sm font-medium">
                        Quantity required
                      </label>

                      <input
                        type="number"
                        min="1"
                        required
                        value={reportQuantity}
                        onChange={(e) => setReportQuantity(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                      />
                    </div>

                    <div className="rounded-lg bg-blue-50 p-4 text-sm text-blue-700">
                      The request will inherit the report's category, urgency
                      and destination location. The original report will remain
                      unchanged.
                    </div>
                  </>
                ) : (
                  <>
                    <div className="grid gap-5 sm:grid-cols-2">
                      <div>
                        <label className="mb-2 block text-sm font-medium">
                          Resource item
                        </label>

                        <select
                          value={item}
                          onChange={(e) => {
                            const selectedItem = e.target.value;
                            setItem(selectedItem);
                            setCategory(
                              selectedItem === "Blankets"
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
                          <option>Other Essential Items</option>
                        </select>
                      </div>

                      <div>
                        <label className="mb-2 block text-sm font-medium">
                          Quantity required
                        </label>

                        <input
                          type="number"
                          min="1"
                          required
                          value={quantity}
                          onChange={(e) => setQuantity(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                        />
                      </div>

                      <div>
                        <label className="mb-2 block text-sm font-medium">
                          Priority
                        </label>

                        <select
                          value={urgency}
                          onChange={(e) =>
                            setUrgency(e.target.value as Urgency)
                          }
                          className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                        >
                          <option value="Normal">Normal</option>
                          <option value="Urgent">Urgent</option>
                        </select>
                      </div>

                      <div>
                        <label className="mb-2 block text-sm font-medium">
                          Category
                        </label>

                        <input
                          value={category}
                          onChange={(e) => setCategory(e.target.value)}
                          required
                          className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45]"
                        />
                      </div>
                    </div>

                    <div className="border-t pt-5">
                      <div className="mb-3 flex items-center gap-2">
                        <MapPin size={19} className="text-[#E98B45]" />
                        <h3 className="font-semibold text-[#172B4D]">
                          Destination Location
                        </h3>
                      </div>

                      <OrganizationLocationPicker
                        address={address}
                        onAddressChange={(newAddress) => {
                          setAddress(newAddress);
                          setLocationConfirmed(false);
                        }}
                        latitude={
                          latitude.trim() === "" ? null : Number(latitude)
                        }
                        longitude={
                          longitude.trim() === "" ? null : Number(longitude)
                        }
                        onLocationChange={(newLatitude, newLongitude) => {
                          setLatitude(
                            newLatitude === null ? "" : String(newLatitude)
                          );
                          setLongitude(
                            newLongitude === null ? "" : String(newLongitude)
                          );
                          setLocationConfirmed(false);
                        }}
                        locationConfirmed={locationConfirmed}
                        onConfirmationChange={setLocationConfirmed}
                        addressLabel="Shelter Destination Address"
                        addressPlaceholder="Enter the location where resources are needed"
                        mapLabel="Pinpoint Resource Delivery Location"
                        confirmationLabel="I confirm that the address and map marker represent the actual destination where resources are needed."
                      />
                    </div>

                    <div className="rounded-lg bg-blue-50 p-4 text-sm text-blue-700">
                      Your request will be submitted as Open and made available
                      for matching with collection centre inventory.
                    </div>
                  </>
                )}

                {locationError && (
                  <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"
                  >
                    {locationError}
                  </div>
                )}

                <div className="flex flex-col-reverse gap-3 border-t pt-5 sm:flex-row sm:justify-end">
                  <button
                    type="button"
                    onClick={closeForm}
                    disabled={submitting}
                    className="rounded-lg border border-slate-200 px-5 py-3 font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                  >
                    Cancel
                  </button>

                  <button
                    type="submit"
                    disabled={submitting}
                    className="flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white hover:bg-[#d77932] disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {submitting
                      ? "Submitting..."
                      : selectedReport
                        ? "Convert to Request"
                        : "Submit Request"}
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
