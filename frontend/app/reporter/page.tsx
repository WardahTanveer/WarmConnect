"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import {
  AlertCircle,
  ArrowUpRight,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Clock,
  Eye,
  Pencil,
  MapPin,
  Plus,
  RefreshCw,
  Search,
  X,
} from "lucide-react";

import ProtectedRoute from "../../components/auth/protected-route";
import { USER_ROLES } from "../../src/lib/auth/roles";
import ReporterDashboardShell from "../../src/components/layout/reporter-dashboard-shell";
import {
  createReport,
  getMyReports,
  getReport,
  updateReport,
  type AssistanceReport,
  type CreateReportPayload,
} from "@/services/reporter/reporter.service";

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

const urgencyStyles: Record<string, string> = {
  low: "bg-blue-50 text-blue-700",
  normal: "bg-slate-100 text-slate-700",
  high: "bg-orange-50 text-orange-700",
  critical: "bg-red-50 text-red-700",
};

const statusStyles: Record<string, string> = {
  pending: "bg-amber-50 text-amber-700",
  approved: "bg-emerald-50 text-emerald-700",
  rejected: "bg-red-50 text-red-700",
  resolved: "bg-blue-50 text-blue-700",
  completed: "bg-emerald-50 text-emerald-700",
};

type ReportFormState = Omit<
  CreateReportPayload,
  "latitude" | "longitude"
> & {
  latitude: number | null;
  longitude: number | null;
};

const initialForm: ReportFormState = {
  category: "Food",
  description: "",
  address: "",
  latitude: null,
  longitude: null,
  urgency: "normal",
};

function normalize(value: string) {
  return (value || "").toLowerCase().trim();
}

function formatDate(value: string) {
  if (!value) return "Date unavailable";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getStatusStyle(status: string) {
  return statusStyles[normalize(status)] ?? "bg-slate-100 text-slate-700";
}

function getUrgencyStyle(urgency: string) {
  return urgencyStyles[normalize(urgency)] ?? "bg-slate-100 text-slate-700";
}

function hasValidLocation(form: ReportFormState) {
  return (
    Boolean(form.address.trim()) &&
    form.latitude !== null &&
    form.longitude !== null
  );
}

export default function ReporterPage() {
  const [reports, setReports] = useState<AssistanceReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState<AssistanceReport | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const [editMode, setEditMode] = useState(false);
  const [savingEdit, setSavingEdit] = useState(false);

  const [form, setForm] = useState<ReportFormState>(initialForm);
  const [editForm, setEditForm] = useState<ReportFormState>(initialForm);
  const [locationConfirmed, setLocationConfirmed] = useState(false);
  const [editLocationConfirmed, setEditLocationConfirmed] = useState(false);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadReports = useCallback(async (showRefresh = false) => {
    setError("");

    if (showRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      const data = await getMyReports();
      setReports(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load assistance reports."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const filteredReports = useMemo(() => {
    return reports.filter((report) => {
      const query = normalize(search);
      const matchesSearch =
        normalize(report.report_id).includes(query) ||
        normalize(report.category).includes(query) ||
        normalize(report.description).includes(query) ||
        normalize(report.address).includes(query);

      const matchesStatus =
        statusFilter === "all" ||
        normalize(report.status) === normalize(statusFilter);

      return matchesSearch && matchesStatus;
    });
  }, [reports, search, statusFilter]);

  const pendingCount = reports.filter(
    (report) => normalize(report.status) === "pending"
  ).length;

  const resolvedCount = reports.filter((report) =>
    ["resolved", "completed"].includes(normalize(report.status))
  ).length;

  function updateField(
    field: "category" | "description" | "urgency",
    value: string
  ) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function openSubmitModal() {
    setForm(initialForm);
    setLocationConfirmed(false);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!form.category.trim() || !form.description.trim()) {
      setError("Please complete the category and description.");
      return;
    }

    if (!hasValidLocation(form) || !locationConfirmed) {
      setError("Please select and confirm the incident location on the map.");
      return;
    }

    setSubmitting(true);

    try {
      const payload: CreateReportPayload = {
        category: form.category.trim(),
        description: form.description.trim(),
        address: form.address.trim(),
        latitude: form.latitude!,
        longitude: form.longitude!,
        urgency: form.urgency,
      };

      const created = await createReport(payload);
      setReports((current) => [created, ...current]);
      setForm(initialForm);
      setLocationConfirmed(false);
      setModalOpen(false);
      setSuccess(`Report ${created.report_id} submitted successfully.`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to submit the assistance report."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function openReportDetails(reportId: string) {
    setSelectedReport(null);
    setDetailError("");
    setEditMode(false);
    setDetailLoading(true);

    try {
      const report = await getReport(reportId);
      setSelectedReport(report);
    } catch (err) {
      setDetailError(
        err instanceof Error ? err.message : "Unable to load report details."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  function startEditing() {
    if (!selectedReport || normalize(selectedReport.status) !== "pending") return;

    setEditForm({
      category: selectedReport.category || "Food",
      description: selectedReport.description || "",
      address: selectedReport.address || "",
      latitude: selectedReport.latitude ?? null,
      longitude: selectedReport.longitude ?? null,
      urgency: selectedReport.urgency || "normal",
    });

    setEditLocationConfirmed(
      Boolean(
        selectedReport.address &&
        selectedReport.latitude !== null &&
        selectedReport.latitude !== undefined &&
        selectedReport.longitude !== null &&
        selectedReport.longitude !== undefined
      )
    );

    setDetailError("");
    setEditMode(true);
  }

  async function handleEditSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedReport || normalize(selectedReport.status) !== "pending") return;

    setDetailError("");

    if (!editForm.category.trim() || !editForm.description.trim()) {
      setDetailError("Please complete the category and description.");
      return;
    }

    if (!hasValidLocation(editForm) || !editLocationConfirmed) {
      setDetailError("Please select and confirm the incident location on the map.");
      return;
    }

    setSavingEdit(true);

    try {
      const updated = await updateReport(selectedReport.report_id, {
        category: editForm.category.trim(),
        description: editForm.description.trim(),
        address: editForm.address.trim(),
        latitude: editForm.latitude!,
        longitude: editForm.longitude!,
        urgency: editForm.urgency,
      });

      setSelectedReport(updated);
      setReports((current) =>
        current.map((report) =>
          report.report_id === updated.report_id ? updated : report
        )
      );
      setEditMode(false);
      setSuccess(`Report ${updated.report_id} updated successfully.`);
    } catch (err) {
      setDetailError(
        err instanceof Error ? err.message : "Unable to update this report."
      );
    } finally {
      setSavingEdit(false);
    }
  }

  function closeDetails() {
    setSelectedReport(null);
    setDetailError("");
    setEditMode(false);
  }

  return (
    <ProtectedRoute allowedRoles={[USER_ROLES.REPORTER]}>
      <ReporterDashboardShell>
        <div className="space-y-8">
          <section className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
            <div>
              <div className="flex items-center gap-2 text-sm font-medium text-[#E98B45]">
                <ClipboardList size={16} />
                Reporter Workspace
              </div>
              <h1 className="mt-2 text-3xl font-bold text-[#172B4D]">
                Assistance Reports
              </h1>
              <p className="mt-2 text-sm text-slate-500">
                Submit winter relief needs and track your reports.
              </p>
            </div>

            <button
              type="button"
              onClick={openSubmitModal}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#E98B45] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#D77832]"
            >
              <Plus size={18} />
              Submit Assistance Report
            </button>
          </section>

          {success && (
            <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
              <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
              <p>{success}</p>
              <button
                type="button"
                onClick={() => setSuccess("")}
                className="ml-auto"
                aria-label="Dismiss success message"
              >
                <X size={16} />
              </button>
            </div>
          )}

          {error && !modalOpen && (
            <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              <p>{error}</p>
              <button
                type="button"
                onClick={() => setError("")}
                className="ml-auto"
                aria-label="Dismiss error message"
              >
                <X size={16} />
              </button>
            </div>
          )}

          <section className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-100 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-sm text-slate-500">Total Reports</p>
                <ClipboardList className="text-[#E98B45]" size={20} />
              </div>
              <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                {loading ? "\u2014" : reports.length}
              </p>
              <p className="mt-2 text-xs text-slate-400">Your submitted reports</p>
            </div>

            <div className="rounded-2xl border border-slate-100 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-sm text-slate-500">Pending</p>
                <Clock className="text-amber-500" size={20} />
              </div>
              <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                {loading ? "\u2014" : pendingCount}
              </p>
              <p className="mt-2 text-xs text-slate-400">Awaiting review</p>
            </div>

            <div className="rounded-2xl border border-slate-100 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-sm text-slate-500">Resolved</p>
                <CheckCircle2 className="text-emerald-500" size={20} />
              </div>
              <p className="mt-4 text-3xl font-bold text-[#172B4D]">
                {loading ? "\u2014" : resolvedCount}
              </p>
              <p className="mt-2 text-xs text-slate-400">Completed or resolved</p>
            </div>
          </section>

          <section className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm">
            <div className="flex flex-col justify-between gap-4 border-b border-slate-100 p-5 md:flex-row md:items-center">
              <div>
                <h2 className="text-lg font-bold text-[#172B4D]">My Reports</h2>
                <p className="mt-1 text-sm text-slate-500">
                  Reports submitted from your account
                </p>
              </div>

              <button
                type="button"
                disabled={refreshing}
                onClick={() => loadReports(true)}
                className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
              >
                <RefreshCw size={16} className={refreshing ? "animate-spin" : ""} />
                Refresh
              </button>
            </div>

            <div className="flex flex-col gap-3 border-b border-slate-100 p-5 md:flex-row">
              <div className="relative flex-1">
                <Search
                  size={17}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search reports by ID, category, address..."
                  className="w-full rounded-lg border border-slate-200 py-2.5 pl-10 pr-4 text-sm outline-none focus:border-[#E98B45]"
                />
              </div>

              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
                className="rounded-lg border border-slate-200 px-4 py-2.5 text-sm text-slate-600 outline-none focus:border-[#E98B45]"
              >
                <option value="all">All statuses</option>
                <option value="pending">Pending</option>
                <option value="approved">Approved</option>
                <option value="rejected">Rejected</option>
                <option value="resolved">Resolved</option>
                <option value="completed">Completed</option>
              </select>
            </div>

            {loading ? (
              <div className="flex flex-col items-center justify-center gap-3 p-16 text-slate-400">
                <RefreshCw size={25} className="animate-spin" />
                <p className="text-sm">Loading your reports...</p>
              </div>
            ) : filteredReports.length === 0 ? (
              <div className="flex flex-col items-center justify-center p-16 text-center">
                <div className="flex h-14 w-14 items-center justify-center rounded-full bg-slate-100 text-slate-400">
                  <ClipboardList size={25} />
                </div>
                <h3 className="mt-4 font-semibold text-[#172B4D]">No reports found</h3>
                <p className="mt-2 max-w-sm text-sm text-slate-500">
                  {reports.length === 0
                    ? "You haven't submitted any assistance reports yet."
                    : "Try changing your search or status filter."}
                </p>
                {reports.length === 0 && (
                  <button
                    type="button"
                    onClick={openSubmitModal}
                    className="mt-5 inline-flex items-center gap-2 rounded-lg bg-[#E98B45] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#D77832]"
                  >
                    <Plus size={16} />
                    Submit your first report
                  </button>
                )}
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[850px] text-left">
                  <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-5 py-4">Report</th>
                      <th className="px-5 py-4">Category</th>
                      <th className="px-5 py-4">Address</th>
                      <th className="px-5 py-4">Urgency</th>
                      <th className="px-5 py-4">Status</th>
                      <th className="px-5 py-4">Submitted</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredReports.map((report) => (
                      <tr
                        key={report.report_id}
                        className="cursor-pointer transition hover:bg-orange-50/50"
                        onClick={() => openReportDetails(report.report_id)}
                        title="Click to view report details"
                      >
                        <td className="px-5 py-4">
                          <p className="font-semibold text-[#172B4D]">
                            {report.report_id}
                          </p>
                          <p className="mt-1 max-w-xs truncate text-xs text-slate-500">
                            {report.description}
                          </p>
                          <button
                            type="button"
                            onClick={(event) => {
                              event.stopPropagation();
                              openReportDetails(report.report_id);
                            }}
                            className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-[#E98B45] hover:underline"
                          >
                            <Eye size={13} /> View details
                          </button>
                        </td>
                        <td className="px-5 py-4 text-sm text-slate-600">
                          {report.category}
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-2 text-sm text-slate-600">
                            <MapPin size={15} className="shrink-0 text-slate-400" />
                            <span className="max-w-xs truncate">{report.address}</span>
                          </div>
                        </td>
                        <td className="px-5 py-4">
                          <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getUrgencyStyle(report.urgency)}`}>
                            {report.urgency}
                          </span>
                        </td>
                        <td className="px-5 py-4">
                          <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getStatusStyle(report.status)}`}>
                            {report.status}
                          </span>
                        </td>
                        <td className="px-5 py-4 text-sm text-slate-500">
                          <div className="flex items-center gap-2">
                            <CalendarDays size={15} />
                            {formatDate(report.created_at)}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {!loading && filteredReports.length > 0 && (
              <div className="border-t border-slate-100 px-5 py-4 text-xs text-slate-500">
                Showing {filteredReports.length} of {reports.length} reports
              </div>
            )}
          </section>
        </div>

        {(detailLoading || detailError || selectedReport) && (
          <div className="fixed inset-0 z-[70] flex items-center justify-center overflow-y-auto bg-black/50 p-4">
            <div className="my-auto w-full max-w-2xl rounded-2xl bg-white shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-100 p-6">
                <div>
                  <h2 className="text-xl font-bold text-[#172B4D]">
                    {editMode ? "Edit Assistance Report" : "Report Details"}
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    {selectedReport?.report_id ?? "Loading report..."}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={closeDetails}
                  disabled={savingEdit}
                  aria-label="Close report details"
                  className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                >
                  <X size={20} />
                </button>
              </div>

              {detailLoading ? (
                <div className="flex items-center justify-center gap-3 p-12 text-slate-400">
                  <RefreshCw size={22} className="animate-spin" />
                  Loading report details...
                </div>
              ) : detailError && !selectedReport ? (
                <div className="p-6">
                  <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                    {detailError}
                  </div>
                  <button
                    type="button"
                    onClick={closeDetails}
                    className="mt-4 rounded-lg border border-slate-200 px-4 py-2 text-sm"
                  >
                    Close
                  </button>
                </div>
              ) : selectedReport && editMode ? (
                <form onSubmit={handleEditSubmit} className="space-y-5 p-6">
                  {detailError && (
                    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                      {detailError}
                    </div>
                  )}

                  <div className="grid gap-5 md:grid-cols-2">
                    <div>
                      <label htmlFor="edit-category" className="mb-2 block text-sm font-medium text-slate-700">
                        Category *
                      </label>
                      <select
                        id="edit-category"
                        value={editForm.category}
                        onChange={(event) => setEditForm((current) => ({ ...current, category: event.target.value }))}
                        required
                        className="w-full rounded-lg border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#E98B45]"
                      >
                        <option value="Food">Food</option>
                        <option value="Blankets">Blankets</option>
                        <option value="Clothing">Winter Clothing</option>
                        <option value="Shelter">Shelter</option>
                        <option value="Medical">Medical Assistance</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>
                    <div>
                      <label htmlFor="edit-urgency" className="mb-2 block text-sm font-medium text-slate-700">
                        Urgency *
                      </label>
                      <select
                        id="edit-urgency"
                        value={editForm.urgency}
                        onChange={(event) => setEditForm((current) => ({ ...current, urgency: event.target.value }))}
                        required
                        className="w-full rounded-lg border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#E98B45]"
                      >
                        <option value="low">Low</option>
                        <option value="normal">Normal</option>
                        <option value="high">High</option>
                        <option value="critical">Critical</option>
                      </select>
                    </div>
                  </div>

                  <div>
                    <label htmlFor="edit-description" className="mb-2 block text-sm font-medium text-slate-700">
                      Description *
                    </label>
                    <textarea
                      id="edit-description"
                      value={editForm.description}
                      onChange={(event) => setEditForm((current) => ({ ...current, description: event.target.value }))}
                      required
                      minLength={10}
                      rows={4}
                      className="w-full resize-y rounded-lg border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#E98B45]"
                    />
                  </div>

                  <OrganizationLocationPicker
                    address={editForm.address}
                    onAddressChange={(address) => {
                      setEditForm((current) => ({ ...current, address }));
                      setEditLocationConfirmed(false);
                    }}
                    latitude={editForm.latitude}
                    longitude={editForm.longitude}
                    onLocationChange={(latitude, longitude) => {
                      setEditForm((current) => ({ ...current, latitude, longitude }));
                      setEditLocationConfirmed(false);
                    }}
                    locationConfirmed={editLocationConfirmed}
                    onConfirmationChange={setEditLocationConfirmed}
                    addressLabel="Incident Address"
                    addressPlaceholder="Enter the location where assistance is needed"
                    mapLabel="Pinpoint Incident Location"
                    confirmationLabel="I confirm that the address and map marker represent the actual incident location."
                  />

                  <div className="flex flex-col-reverse justify-end gap-3 border-t border-slate-100 pt-5 sm:flex-row">
                    <button
                      type="button"
                      disabled={savingEdit}
                      onClick={() => setEditMode(false)}
                      className="rounded-lg border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={savingEdit}
                      className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 text-sm font-semibold text-white hover:bg-[#D77832] disabled:opacity-60"
                    >
                      {savingEdit ? (
                        <>
                          <RefreshCw size={16} className="animate-spin" />
                          Saving...
                        </>
                      ) : "Save Changes"}
                    </button>
                  </div>
                </form>
              ) : selectedReport ? (
                <div className="space-y-5 p-6">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getStatusStyle(selectedReport.status)}`}>
                      {selectedReport.status}
                    </span>
                    <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getUrgencyStyle(selectedReport.urgency)}`}>
                      {selectedReport.urgency} urgency
                    </span>
                    <span className="text-sm text-slate-500">
                      {formatDate(selectedReport.created_at)}
                    </span>
                  </div>

                  <div className="grid gap-4 sm:grid-cols-2">
                    <div className="rounded-xl bg-slate-50 p-4">
                      <p className="text-xs font-semibold uppercase text-slate-500">Category</p>
                      <p className="mt-2 font-semibold text-[#172B4D]">{selectedReport.category || "Not provided"}</p>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-4">
                      <p className="text-xs font-semibold uppercase text-slate-500">Incident Address</p>
                      <p className="mt-2 font-semibold text-[#172B4D]">{selectedReport.address || "Not provided"}</p>
                    </div>
                  </div>

                  <div className="rounded-xl border border-slate-100 p-4">
                    <p className="text-xs font-semibold uppercase text-slate-500">Description</p>
                    <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-700">
                      {selectedReport.description || "No description"}
                    </p>
                  </div>

                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="text-xs font-semibold uppercase text-slate-500">Map Coordinates</p>
                    <p className="mt-2 text-sm text-slate-700">
                      Latitude: {selectedReport.latitude ?? "Unavailable"}
                    </p>
                    <p className="text-sm text-slate-700">
                      Longitude: {selectedReport.longitude ?? "Unavailable"}
                    </p>
                  </div>

                  <div className="flex flex-col-reverse justify-end gap-3 border-t border-slate-100 pt-5 sm:flex-row">
                    <button
                      type="button"
                      onClick={closeDetails}
                      className="rounded-lg border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50"
                    >
                      Close
                    </button>
                    {normalize(selectedReport.status) === "pending" && (
                      <button
                        type="button"
                        onClick={startEditing}
                        className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 text-sm font-semibold text-white hover:bg-[#D77832]"
                      >
                        <Pencil size={16} />
                        Edit Report
                      </button>
                    )}
                  </div>
                </div>
              ) : null}
            </div>
          </div>
        )}

        {modalOpen && (
          <div className="fixed inset-0 z-[60] flex items-center justify-center overflow-y-auto bg-black/50 p-4">
            <div className="my-auto w-full max-w-2xl rounded-2xl bg-white shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-100 p-6">
                <div>
                  <h2 className="text-xl font-bold text-[#172B4D]">
                    Submit Assistance Report
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Provide details about the assistance needed.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  disabled={submitting}
                  aria-label="Close report form"
                  className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                >
                  <X size={20} />
                </button>
              </div>

              <form onSubmit={handleSubmit} className="space-y-5 p-6">
                {error && (
                  <div className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                    <AlertCircle size={17} className="mt-0.5 shrink-0" />
                    <p>{error}</p>
                  </div>
                )}

                <div className="grid gap-5 md:grid-cols-2">
                  <div>
                    <label className="mb-2 block text-sm font-medium text-slate-700">
                      Assistance Category *
                    </label>
                    <select
                      value={form.category}
                      onChange={(event) => updateField("category", event.target.value)}
                      required
                      className="w-full rounded-lg border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#E98B45]"
                    >
                      <option value="Food">Food</option>
                      <option value="Blankets">Blankets</option>
                      <option value="Clothing">Winter Clothing</option>
                      <option value="Shelter">Shelter</option>
                      <option value="Medical">Medical Assistance</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-2 block text-sm font-medium text-slate-700">
                      Urgency *
                    </label>
                    <select
                      value={form.urgency}
                      onChange={(event) => updateField("urgency", event.target.value)}
                      required
                      className="w-full rounded-lg border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#E98B45]"
                    >
                      <option value="low">Low</option>
                      <option value="normal">Normal</option>
                      <option value="high">High</option>
                      <option value="critical">Critical</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">
                    Description *
                  </label>
                  <textarea
                    value={form.description}
                    onChange={(event) => updateField("description", event.target.value)}
                    required
                    minLength={10}
                    rows={4}
                    placeholder="Describe the assistance needed and relevant details..."
                    className="w-full resize-y rounded-lg border border-slate-200 px-4 py-3 text-sm outline-none focus:border-[#E98B45]"
                  />
                </div>

                <OrganizationLocationPicker
                  address={form.address}
                  onAddressChange={(address) => {
                    setForm((current) => ({ ...current, address }));
                    setLocationConfirmed(false);
                  }}
                  latitude={form.latitude}
                  longitude={form.longitude}
                  onLocationChange={(latitude, longitude) => {
                    setForm((current) => ({ ...current, latitude, longitude }));
                    setLocationConfirmed(false);
                  }}
                  locationConfirmed={locationConfirmed}
                  onConfirmationChange={setLocationConfirmed}
                  addressLabel="Incident Address"
                  addressPlaceholder="Enter the location where assistance is needed"
                  mapLabel="Pinpoint Incident Location"
                  confirmationLabel="I confirm that the address and map marker represent the actual incident location."
                />

                <div className="flex flex-col-reverse justify-end gap-3 border-t border-slate-100 pt-5 sm:flex-row">
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={() => setModalOpen(false)}
                    className="rounded-lg border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 text-sm font-semibold text-white hover:bg-[#D77832] disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {submitting ? (
                      <>
                        <RefreshCw size={16} className="animate-spin" />
                        Submitting...
                      </>
                    ) : (
                      <>
                        Submit Report
                        <ArrowUpRight size={16} />
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </ReporterDashboardShell>
    </ProtectedRoute>
  );
}
