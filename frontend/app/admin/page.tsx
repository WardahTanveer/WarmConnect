
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ClipboardList,
  Clock3,
  CheckCircle2,
  AlertTriangle,
  HandHeart,
  Users,
  Building2,
  RefreshCw,
  Search,
  Eye,
  X,
  MapPin,
  Phone,
  User,
  CalendarDays,
  FileText,
  ShieldCheck,
  UserRoundCog,
  PackageSearch,
} from "lucide-react";

import StatCard from "@/components/dashboard/stat-card";
import DeliveryTrackingPanel from "../../components/deliveries/DeliveryTrackingPanel";

import {
  getAdminOverview,
  getAllAdminReports,
  updateAdminReportStatus,
  getAllAdminUsers,
  updateAdminUserStatus,
  getAllAdminShelterRequests,
  type AdminShelterRequest,
  type AdminOverview,
  type AdminAssistanceReport,
  type AdminUser,
} from "@/services/admin/admin.service";

type StatusFilter = "all" | "pending" | "approved" | "rejected" | "resolved";
type UrgencyFilter = "all" | "low" | "medium" | "high" | "critical";
type ReportStatus = "approved" | "rejected" | "resolved";

type UserRoleFilter =
  | "all"
  | "reporter"
  | "shelter"
  | "collection_centre"
  | "volunteer"
  | "admin";

type RequestStatusFilter = "all" | "open" | "fulfilled";

function formatDate(dateString?: string) {
  if (!dateString) return "Not available";

  const date = new Date(dateString);

  if (Number.isNaN(date.getTime())) return dateString;

  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getStatusStyle(status: string) {
  switch (status.toLowerCase()) {
    case "approved":
      return "bg-blue-100 text-blue-700";
    case "resolved":
    case "fulfilled":
      return "bg-emerald-100 text-emerald-700";
    case "rejected":
      return "bg-red-100 text-red-700";
    case "verified":
      return "bg-purple-100 text-purple-700";
    case "open":
      return "bg-amber-100 text-amber-700";
    case "pending":
    default:
      return "bg-amber-100 text-amber-700";
  }
}

function formatRole(role?: string) {
  if (!role) return "Unknown";

  const roleLabels: Record<string, string> = {
    reporter: "Reporter",
    shelter: "Shelter",
    collection_centre: "Collection Centre",
    volunteer: "Volunteer",
    admin: "Admin",
  };

  return roleLabels[role.toLowerCase()] || role.replace(/_/g, " ");
}

function getRoleStyle(role?: string) {
  switch (role?.toLowerCase()) {
    case "admin":
      return "bg-purple-100 text-purple-700";
    case "collection_centre":
      return "bg-blue-100 text-blue-700";
    case "shelter":
      return "bg-orange-100 text-orange-700";
    case "volunteer":
      return "bg-emerald-100 text-emerald-700";
    case "reporter":
      return "bg-slate-100 text-slate-700";
    default:
      return "bg-slate-100 text-slate-600";
  }
}

function getUrgencyStyle(urgency: string) {
  switch (urgency.toLowerCase()) {
    case "critical":
      return "bg-red-100 text-red-700";
    case "high":
    case "urgent":
      return "bg-orange-100 text-orange-700";
    case "medium":
    case "normal":
      return "bg-amber-100 text-amber-700";
    case "low":
      return "bg-emerald-100 text-emerald-700";
    default:
      return "bg-slate-100 text-slate-700";
  }
}

export default function AdminPage() {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [reports, setReports] = useState<AdminAssistanceReport[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [shelterRequests, setShelterRequests] = useState<AdminShelterRequest[]>([]);

  const [loading, setLoading] = useState(true);
  const [reportsLoading, setReportsLoading] = useState(true);
  const [usersLoading, setUsersLoading] = useState(true);
  const [requestsLoading, setRequestsLoading] = useState(true);

  const [error, setError] = useState<string | null>(null);
  const [reportsError, setReportsError] = useState<string | null>(null);
  const [usersError, setUsersError] = useState<string | null>(null);
  const [requestsError, setRequestsError] = useState<string | null>(null);

  const [requestSearchQuery, setRequestSearchQuery] = useState("");
  const [requestStatusFilter, setRequestStatusFilter] =
    useState<RequestStatusFilter>("all");

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [urgencyFilter, setUrgencyFilter] = useState<UrgencyFilter>("all");

  const [userSearchQuery, setUserSearchQuery] = useState("");
  const [userRoleFilter, setUserRoleFilter] = useState<UserRoleFilter>("all");

  const [selectedReport, setSelectedReport] =
    useState<AdminAssistanceReport | null>(null);

  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  const [updatingUserId, setUpdatingUserId] = useState<string | null>(null);
  const [userActionError, setUserActionError] = useState<string | null>(null);
  const [userActionSuccess, setUserActionSuccess] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await getAdminOverview();

      if (!response.success) {
        throw new Error(response.message || "Failed to load admin overview");
      }

      setOverview(response.overview);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load admin dashboard statistics"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const loadReports = useCallback(async () => {
    setReportsLoading(true);
    setReportsError(null);

    try {
      const response = await getAllAdminReports();

      if (!response.success) {
        throw new Error(response.message || "Failed to load assistance reports");
      }

      setReports(response.reports ?? []);
    } catch (err) {
      setReportsError(
        err instanceof Error
          ? err.message
          : "Unable to load assistance reports"
      );
    } finally {
      setReportsLoading(false);
    }
  }, []);

  const loadUsers = useCallback(async () => {
    setUsersLoading(true);
    setUsersError(null);

    try {
      const response = await getAllAdminUsers();

      if (!response.success) {
        throw new Error(response.message || "Failed to load registered users");
      }

      setUsers(response.users ?? []);
    } catch (err) {
      setUsersError(
        err instanceof Error ? err.message : "Unable to load registered users"
      );
    } finally {
      setUsersLoading(false);
    }
  }, []);

  const loadShelterRequests = useCallback(async () => {
    setRequestsLoading(true);
    setRequestsError(null);

    try {
      const response = await getAllAdminShelterRequests();

      if (!response.success) {
        throw new Error(response.message || "Failed to load shelter requests");
      }

      setShelterRequests(response.requests ?? []);
    } catch (err) {
      setRequestsError(
        err instanceof Error ? err.message : "Unable to load shelter requests"
      );
    } finally {
      setRequestsLoading(false);
    }
  }, []);

  const refreshDashboard = useCallback(() => {
    loadOverview();
    loadReports();
    loadUsers();
    loadShelterRequests();
  }, [loadOverview, loadReports, loadUsers, loadShelterRequests]);

  useEffect(() => {
    refreshDashboard();
  }, [refreshDashboard]);

  const filteredReports = useMemo(() => {
    return reports.filter((report) => {
      const query = searchQuery.toLowerCase().trim();

      const matchesSearch =
        !query ||
        report.report_id?.toLowerCase().includes(query) ||
        report.category?.toLowerCase().includes(query) ||
        report.location?.toLowerCase().includes(query) ||
        report.reporter_id?.toLowerCase().includes(query);

      const matchesStatus =
        statusFilter === "all" ||
        report.status?.toLowerCase() === statusFilter;

      const matchesUrgency =
        urgencyFilter === "all" ||
        report.urgency?.toLowerCase() === urgencyFilter;

      return matchesSearch && matchesStatus && matchesUrgency;
    });
  }, [reports, searchQuery, statusFilter, urgencyFilter]);

  const filteredUsers = useMemo(() => {
    const query = userSearchQuery.toLowerCase().trim();

    return users.filter((user) => {
      const matchesSearch =
        !query ||
        user.user_id?.toLowerCase().includes(query) ||
        user.name?.toLowerCase().includes(query) ||
        user.email?.toLowerCase().includes(query);

      const matchesRole =
        userRoleFilter === "all" ||
        user.role?.toLowerCase() === userRoleFilter;

      return matchesSearch && matchesRole;
    });
  }, [users, userSearchQuery, userRoleFilter]);

  const filteredShelterRequests = useMemo(() => {
    const query = requestSearchQuery.toLowerCase().trim();

    return shelterRequests.filter((request) => {
      const id = request.request_id.toLowerCase();
      const shelter = request.shelter_id.toLowerCase();
      const item = request.item_name.toLowerCase();
      const category = request.category.toLowerCase();
      const status = request.status.toLowerCase();

      const matchesSearch =
        !query ||
        id.includes(query) ||
        shelter.includes(query) ||
        item.includes(query) ||
        category.includes(query);

      const matchesStatus =
        requestStatusFilter === "all" ||
        status === requestStatusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [shelterRequests, requestSearchQuery, requestStatusFilter]);

  async function handleStatusUpdate(status: ReportStatus) {
    if (!selectedReport || updatingStatus) return;

    const actionLabels: Record<ReportStatus, string> = {
      approved: "approve",
      rejected: "reject",
      resolved: "mark as resolved",
    };

    const confirmed = window.confirm(
      `Are you sure you want to ${actionLabels[status]} report ${selectedReport.report_id}?`
    );

    if (!confirmed) return;

    setUpdatingStatus(true);
    setActionError(null);
    setActionSuccess(null);

    try {
      const response = await updateAdminReportStatus(
        selectedReport.report_id,
        status
      );

      if (!response.success) {
        throw new Error(response.message || "Failed to update report status");
      }

      setActionSuccess(
        `Report ${selectedReport.report_id} successfully ${status}.`
      );

      setSelectedReport(null);

      await Promise.all([loadOverview(), loadReports()]);
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to update report status"
      );
    } finally {
      setUpdatingStatus(false);
    }
  }

  async function handleUserStatusToggle(user: AdminUser) {
    if (typeof user.is_active !== "boolean" || updatingUserId) return;

    const nextStatus = !user.is_active;
    const action = nextStatus ? "activate" : "deactivate";

    const confirmed = window.confirm(
      `Are you sure you want to ${action} the account for ${user.name || user.email}?`
    );

    if (!confirmed) return;

    setUpdatingUserId(user.user_id);
    setUserActionError(null);
    setUserActionSuccess(null);

    try {
      const response = await updateAdminUserStatus(
        user.user_id,
        nextStatus
      );

      if (!response.success) {
        throw new Error(response.message || "Failed to update account status");
      }

      setUsers((currentUsers) =>
        currentUsers.map((currentUser) =>
          currentUser.user_id === user.user_id
            ? response.user
            : currentUser
        )
      );

      setUserActionSuccess(
        `${user.name || user.email}'s account has been ${nextStatus ? "activated" : "deactivated"}.`
      );

      await loadOverview();
    } catch (err) {
      setUserActionError(
        err instanceof Error
          ? err.message
          : "Unable to update account status"
      );
    } finally {
      setUpdatingUserId(null);
    }
  }

  const stats = [
    {
      title: "Total Reports",
      value: overview?.total_reports ?? 0,
      description: "All assistance reports",
      icon: ClipboardList,
    },
    {
      title: "Pending Reports",
      value: overview?.pending_reports ?? 0,
      description: "Awaiting admin review",
      icon: Clock3,
    },
    {
      title: "Approved Reports",
      value: overview?.approved_reports ?? 0,
      description: "Approved assistance reports",
      icon: CheckCircle2,
    },
    {
      title: "High Urgency",
      value: overview?.high_urgency_reports ?? 0,
      description: "High or critical priority",
      icon: AlertTriangle,
    },
    {
      title: "Shelter Requests",
      value: overview?.total_shelter_requests ?? 0,
      description: "Requests submitted by shelters",
      icon: HandHeart,
    },
    {
      title: "Registered Users",
      value: overview?.total_users ?? 0,
      description: "All platform users",
      icon: Users,
    },
    {
      title: "Collection Centres",
      value: overview?.total_collection_centres ?? 0,
      description: "Registered collection centres",
      icon: Building2,
    },
    {
      title: "Resolved Reports",
      value: overview?.resolved_reports ?? 0,
      description: "Resolved assistance reports",
      icon: CheckCircle2,
    },
  ];

  return (
    <>
      <section>
        <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-bold text-[#172B4D]">
              Admin Dashboard
            </h1>
            <p className="mt-2 text-sm text-slate-500">
              Monitor reports, shelter needs, users and winter relief operations.
            </p>
          </div>

          <button
            type="button"
            onClick={refreshDashboard}
            disabled={loading || reportsLoading || usersLoading || requestsLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#172B4D] px-4 py-2.5 text-sm font-medium text-white transition hover:bg-[#243D65] disabled:opacity-60"
          >
            <RefreshCw
              size={16}
              className={
                loading || reportsLoading || usersLoading || requestsLoading
                  ? "animate-spin"
                  : ""
              }
            />
            Refresh
          </button>
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4">
            <p className="font-semibold text-red-700">
              Unable to load Admin statistics
            </p>
            <p className="mt-1 text-sm text-red-600">{error}</p>
            <button
              type="button"
              onClick={loadOverview}
              className="mt-3 rounded-lg border border-red-200 px-4 py-2 text-sm text-red-700"
            >
              Retry
            </button>
          </div>
        )}

        {loading && !overview && (
          <div className="mb-6 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500">
            Loading live statistics...
          </div>
        )}

        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
          {stats.map((stat) => (
            <StatCard
              key={stat.title}
              title={stat.title}
              value={loading && !overview ? "..." : stat.value.toLocaleString()}
              description={stat.description}
              icon={stat.icon}
            />
          ))}
        </div>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1fr_320px]">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-bold text-[#172B4D]">
            Reports Overview
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            Live summary of assistance reports managed by WarmConnect.
          </p>

          <div className="mt-6 space-y-5">
            {[
              {
                label: "Pending",
                value: overview?.pending_reports ?? 0,
                color: "bg-amber-400",
                textColor: "text-amber-600",
              },
              {
                label: "Approved",
                value: overview?.approved_reports ?? 0,
                color: "bg-blue-500",
                textColor: "text-blue-600",
              },
              {
                label: "Resolved",
                value: overview?.resolved_reports ?? 0,
                color: "bg-emerald-500",
                textColor: "text-emerald-600",
              },
            ].map((item) => (
              <div key={item.label}>
                <div className="mb-2 flex justify-between text-sm">
                  <span className="text-slate-600">{item.label}</span>
                  <span className={`font-semibold ${item.textColor}`}>
                    {item.value}
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className={`h-full rounded-full ${item.color}`}
                    style={{
                      width: `${
                        overview && overview.total_reports > 0
                          ? (item.value / overview.total_reports) * 100
                          : 0
                      }%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#172B4D] p-6 text-white shadow-sm">
          <p className="text-sm text-slate-300">Network status</p>
          <h2 className="mt-3 text-2xl font-bold">Operations Overview</h2>
          <p className="mt-3 text-sm leading-6 text-slate-300">
            WarmConnect administration is connected to the live backend.
            Current platform statistics are retrieved from DynamoDB through
            protected Admin APIs.
          </p>
          <div className="mt-7 rounded-lg bg-white/10 p-4">
            <p className="text-xs text-slate-300">Backend integration</p>
            <p className="mt-1 font-semibold">
              {error || reportsError || usersError || requestsError
                ? "Connection issue"
                : loading || reportsLoading || usersLoading || requestsLoading
                  ? "Loading..."
                  : "Connected"}
            </p>
          </div>
        </div>
      </section>

      {/* ADMIN ASSISTANCE REPORTS */}

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-6 flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <h2 className="text-xl font-bold text-[#172B4D]">
              Assistance Reports
            </h2>
            <p className="mt-2 text-sm text-slate-500">
              Review, inspect and manage assistance reports submitted to WarmConnect.
            </p>
          </div>

          <div className="text-sm text-slate-500">
            Showing{" "}
            <span className="font-semibold text-[#172B4D]">
              {filteredReports.length}
            </span>{" "}
            of{" "}
            <span className="font-semibold text-[#172B4D]">
              {reports.length}
            </span>{" "}
            reports
          </div>
        </div>

        {actionSuccess && (
          <div className="mb-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-700">
            {actionSuccess}
          </div>
        )}

        {actionError && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {actionError}
          </div>
        )}

        <div className="mb-6 grid gap-3 md:grid-cols-3">
          <div className="relative">
            <Search
              size={18}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search ID, category, location..."
              className="w-full rounded-lg border border-slate-200 py-2.5 pl-10 pr-4 text-sm outline-none focus:border-[#172B4D]"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as StatusFilter)}
            className="rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-[#172B4D]"
          >
            <option value="all">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="resolved">Resolved</option>
          </select>

          <select
            value={urgencyFilter}
            onChange={(e) => setUrgencyFilter(e.target.value as UrgencyFilter)}
            className="rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-[#172B4D]"
          >
            <option value="all">All Urgency Levels</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
        </div>

        {reportsError && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4">
            <p className="font-semibold text-red-700">
              Unable to load assistance reports
            </p>
            <p className="mt-1 text-sm text-red-600">{reportsError}</p>
            <button
              type="button"
              onClick={loadReports}
              className="mt-3 rounded-lg border border-red-200 px-4 py-2 text-sm text-red-700"
            >
              Retry
            </button>
          </div>
        )}

        {reportsLoading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            <RefreshCw size={24} className="mx-auto animate-spin" />
            <p className="mt-3">Loading assistance reports...</p>
          </div>
        ) : reportsError ? null : filteredReports.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 p-10 text-center">
            <ClipboardList size={32} className="mx-auto text-slate-300" />
            <h3 className="mt-3 font-semibold text-slate-700">
              No reports found
            </h3>
            <p className="mt-1 text-sm text-slate-500">
              Try changing your search query or filters.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-100">
            <table className="w-full min-w-[950px] text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-4 font-semibold">Report ID</th>
                  <th className="px-4 py-4 font-semibold">Category</th>
                  <th className="px-4 py-4 font-semibold">Location</th>
                  <th className="px-4 py-4 font-semibold">Urgency</th>
                  <th className="px-4 py-4 font-semibold">Status</th>
                  <th className="px-4 py-4 font-semibold">Submitted</th>
                  <th className="px-4 py-4 font-semibold">Reporter</th>
                  <th className="px-4 py-4 font-semibold">Action</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {filteredReports.map((report) => (
                  <tr key={report.report_id} className="hover:bg-slate-50">
                    <td className="px-4 py-4 font-medium text-[#172B4D]">
                      {report.report_id}
                    </td>
                    <td className="px-4 py-4 text-slate-700">
                      {report.category || "N/A"}
                    </td>
                    <td className="max-w-[200px] px-4 py-4 text-slate-600">
                      <span className="block truncate">
                        {report.location || "N/A"}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getUrgencyStyle(
                          report.urgency
                        )}`}
                      >
                        {report.urgency || "N/A"}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getStatusStyle(
                          report.status
                        )}`}
                      >
                        {report.status || "N/A"}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-slate-600">
                      {formatDate(report.created_at)}
                    </td>
                    <td className="px-4 py-4 text-slate-600">
                      <span className="block max-w-[140px] truncate">
                        {report.reporter_id || "N/A"}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedReport(report);
                          setActionError(null);
                        }}
                        className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-[#172B4D] hover:bg-slate-100"
                      >
                        <Eye size={15} />
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ADMIN USER MANAGEMENT */}

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-6 flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="flex items-center gap-2">
              <UserRoundCog size={22} className="text-[#172B4D]" />
              <h2 className="text-xl font-bold text-[#172B4D]">
                User Management
              </h2>
            </div>
            <p className="mt-2 text-sm text-slate-500">
              View registered WarmConnect users and manage their account status.
            </p>
          </div>

          <div className="text-sm text-slate-500">
            Showing{" "}
            <span className="font-semibold text-[#172B4D]">
              {filteredUsers.length}
            </span>{" "}
            of{" "}
            <span className="font-semibold text-[#172B4D]">{users.length}</span>{" "}
            users
          </div>
        </div>

        {userActionError && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {userActionError}
          </div>
        )}

        {userActionSuccess && (
          <div className="mb-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
            {userActionSuccess}
          </div>
        )}

        <div className="mb-6 grid gap-3 md:grid-cols-[1fr_260px_auto]">
          <div className="relative">
            <Search
              size={18}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              value={userSearchQuery}
              onChange={(e) => setUserSearchQuery(e.target.value)}
              placeholder="Search user ID, name, or email..."
              className="w-full rounded-lg border border-slate-200 py-2.5 pl-10 pr-4 text-sm outline-none focus:border-[#172B4D]"
            />
          </div>

          <select
            value={userRoleFilter}
            onChange={(e) => setUserRoleFilter(e.target.value as UserRoleFilter)}
            className="rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-[#172B4D]"
          >
            <option value="all">All Roles</option>
            <option value="reporter">Reporter</option>
            <option value="shelter">Shelter</option>
            <option value="collection_centre">Collection Centre</option>
            <option value="volunteer">Volunteer</option>
            <option value="admin">Admin</option>
          </select>

          <button
            type="button"
            onClick={loadUsers}
            disabled={usersLoading || updatingUserId !== null}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-[#172B4D] transition hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw size={16} className={usersLoading ? "animate-spin" : ""} />
            Refresh Users
          </button>
        </div>

        {usersError && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4">
            <p className="font-semibold text-red-700">
              Unable to load registered users
            </p>
            <p className="mt-1 text-sm text-red-600">{usersError}</p>
            <button
              type="button"
              onClick={loadUsers}
              className="mt-3 rounded-lg border border-red-200 px-4 py-2 text-sm text-red-700 hover:bg-red-100"
            >
              Retry
            </button>
          </div>
        )}

        {usersLoading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            <RefreshCw size={24} className="mx-auto animate-spin" />
            <p className="mt-3">Loading registered users...</p>
          </div>
        ) : usersError ? null : filteredUsers.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 p-10 text-center">
            <Users size={32} className="mx-auto text-slate-300" />
            <h3 className="mt-3 font-semibold text-slate-700">No users found</h3>
            <p className="mt-1 text-sm text-slate-500">
              Try changing your search query or role filter.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-100">
            <table className="w-full min-w-[950px] text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-4 font-semibold">User ID</th>
                  <th className="px-4 py-4 font-semibold">Name</th>
                  <th className="px-4 py-4 font-semibold">Email</th>
                  <th className="px-4 py-4 font-semibold">Role</th>
                  <th className="px-4 py-4 font-semibold">Account Status</th>
                  <th className="px-4 py-4 font-semibold">Actions</th>
                  <th className="px-4 py-4 font-semibold">Registered</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {filteredUsers.map((user) => (
                  <tr key={user.user_id} className="hover:bg-slate-50">
                    <td className="max-w-[180px] px-4 py-4 font-medium text-[#172B4D]">
                      <span className="block truncate" title={user.user_id}>
                        {user.user_id || "N/A"}
                      </span>
                    </td>

                    <td className="px-4 py-4 text-slate-700">
                      {user.name || "N/A"}
                    </td>

                    <td className="px-4 py-4 text-slate-600">
                      {user.email || "N/A"}
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${getRoleStyle(user.role)}`}
                      >
                        {formatRole(user.role)}
                      </span>
                    </td>

                    <td className="px-4 py-4">
                      {typeof user.is_active === "boolean" ? (
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            user.is_active
                              ? "bg-emerald-100 text-emerald-700"
                              : "bg-red-100 text-red-700"
                          }`}
                        >
                          {user.is_active ? "Active" : "Inactive"}
                        </span>
                      ) : (
                        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">
                          Unknown
                        </span>
                      )}
                    </td>

                    <td className="px-4 py-4">
                      {typeof user.is_active === "boolean" ? (
                        <button
                          type="button"
                          onClick={() => handleUserStatusToggle(user)}
                          disabled={updatingUserId !== null}
                          className={`rounded-lg px-3 py-2 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${
                            user.is_active
                              ? "border border-red-200 text-red-700 hover:bg-red-50"
                              : "border border-emerald-200 text-emerald-700 hover:bg-emerald-50"
                          }`}
                        >
                          {updatingUserId === user.user_id
                            ? "Updating..."
                            : user.is_active
                              ? "Deactivate"
                              : "Activate"}
                        </button>
                      ) : (
                        <span className="text-xs text-slate-400">
                          Unavailable
                        </span>
                      )}
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 text-slate-600">
                      {formatDate(user.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <p className="mt-4 text-xs leading-5 text-slate-500">
          Administrators can activate or deactivate registered accounts.
          Deactivated accounts may no longer access protected services.
        </p>
      </section>

      {/* ADMIN SHELTER REQUESTS MANAGEMENT */}

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-6 flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="flex items-center gap-2">
              <PackageSearch size={22} className="text-[#172B4D]" />
              <h2 className="text-xl font-bold text-[#172B4D]">
                Shelter Requests
              </h2>
            </div>
            <p className="mt-2 text-sm text-slate-500">
              Review requests submitted by shelters and monitor their current status.
            </p>
          </div>

          <div className="text-sm text-slate-500">
            Showing{" "}
            <span className="font-semibold text-[#172B4D]">
              {filteredShelterRequests.length}
            </span>{" "}
            of{" "}
            <span className="font-semibold text-[#172B4D]">
              {shelterRequests.length}
            </span>{" "}
            requests
          </div>
        </div>

        <div className="mb-6 grid gap-3 md:grid-cols-[1fr_240px_auto]">
          <div className="relative">
            <Search
              size={18}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              value={requestSearchQuery}
              onChange={(e) => setRequestSearchQuery(e.target.value)}
              placeholder="Search request ID, shelter ID, or item..."
              className="w-full rounded-lg border border-slate-200 py-2.5 pl-10 pr-4 text-sm outline-none focus:border-[#172B4D]"
            />
          </div>

          <select
            value={requestStatusFilter}
            onChange={(e) =>
              setRequestStatusFilter(e.target.value as RequestStatusFilter)
            }
            className="rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-[#172B4D]"
          >
            <option value="all">All Request Statuses</option>
            <option value="open">Open</option>
            <option value="fulfilled">Fulfilled</option>
          </select>

          <button
            type="button"
            onClick={loadShelterRequests}
            disabled={requestsLoading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-[#172B4D] transition hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw
              size={16}
              className={requestsLoading ? "animate-spin" : ""}
            />
            Refresh Requests
          </button>
        </div>

        {requestsError && (
          <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4">
            <p className="font-semibold text-red-700">
              Unable to load shelter requests
            </p>
            <p className="mt-1 text-sm text-red-600">{requestsError}</p>
            <button
              type="button"
              onClick={loadShelterRequests}
              className="mt-3 rounded-lg border border-red-200 px-4 py-2 text-sm text-red-700 hover:bg-red-100"
            >
              Retry
            </button>
          </div>
        )}

        {requestsLoading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            <RefreshCw size={24} className="mx-auto animate-spin" />
            <p className="mt-3">Loading shelter requests...</p>
          </div>
        ) : requestsError ? null : filteredShelterRequests.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 p-10 text-center">
            <HandHeart size={32} className="mx-auto text-slate-300" />
            <h3 className="mt-3 font-semibold text-slate-700">
              No shelter requests found
            </h3>
            <p className="mt-1 text-sm text-slate-500">
              Try changing the search or status filter.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-100">
            <table className="w-full min-w-[1050px] text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-4 font-semibold">Request ID</th>
                  <th className="px-4 py-4 font-semibold">Shelter ID</th>
                  <th className="px-4 py-4 font-semibold">Requested Item</th>
                  <th className="px-4 py-4 font-semibold">Quantity / Progress</th>
                  <th className="px-4 py-4 font-semibold">Urgency</th>
                  <th className="px-4 py-4 font-semibold">Status</th>
                  <th className="px-4 py-4 font-semibold">Submitted</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {filteredShelterRequests.map((request) => (
                  <tr key={request.request_id} className="hover:bg-slate-50">
                    <td className="px-4 py-4 font-medium text-[#172B4D]">
                      <span
                        className="block max-w-[150px] truncate"
                        title={request.request_id}
                      >
                        {request.request_id}
                      </span>
                    </td>

                    <td className="px-4 py-4 text-slate-600">
                      <span
                        className="block max-w-[150px] truncate"
                        title={request.shelter_id}
                      >
                        {request.shelter_id}
                      </span>
                    </td>

                    <td className="px-4 py-4 text-slate-700">
                      <p className="font-medium">{request.item_name}</p>
                      <p className="mt-1 text-xs capitalize text-slate-500">
                        {request.category}
                      </p>
                    </td>

                    <td className="px-4 py-4 text-slate-600">
                      <p className="font-medium">
                        {request.fulfilled_quantity} / {request.quantity} fulfilled
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        {request.allocated_quantity} allocated
                      </p>
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getUrgencyStyle(request.urgency)}`}
                      >
                        {request.urgency}
                      </span>
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${getStatusStyle(request.status)}`}
                      >
                        {request.status}
                      </span>
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 text-slate-600">
                      {formatDate(request.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <p className="mt-4 text-xs leading-5 text-slate-500">
          Shelter requests are displayed using the current request schema.
          Allocation and fulfilment quantities reflect the values recorded by
          the backend. This section is read-only.
        </p>
      </section>

      {/* DELIVERY TRACKING */}

      <DeliveryTrackingPanel
        title="Delivery Tracking"
        description="Monitor deliveries across all collection centres, shelters and volunteers."
      />

      {/* REPORT DETAILS MODAL */}

      {selectedReport && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4"
          onClick={() => {
            if (!updatingStatus) setSelectedReport(null);
          }}
        >
          <div
            className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="sticky top-0 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-5">
              <div>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  Assistance Report
                </p>
                <h2 className="mt-1 text-xl font-bold text-[#172B4D]">
                  {selectedReport.report_id}
                </h2>
              </div>

              <button
                type="button"
                disabled={updatingStatus}
                onClick={() => setSelectedReport(null)}
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
              >
                <X size={20} />
              </button>
            </div>

            <div className="space-y-6 p-6">
              <div className="flex flex-wrap gap-3">
                <span
                  className={`rounded-full px-3 py-1.5 text-sm font-semibold capitalize ${getStatusStyle(
                    selectedReport.status
                  )}`}
                >
                  {selectedReport.status}
                </span>

                <span
                  className={`rounded-full px-3 py-1.5 text-sm font-semibold capitalize ${getUrgencyStyle(
                    selectedReport.urgency
                  )}`}
                >
                  {selectedReport.urgency} urgency
                </span>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-slate-200 p-4">
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <ClipboardList size={16} />
                    Category
                  </div>
                  <p className="mt-2 font-semibold text-[#172B4D]">
                    {selectedReport.category || "Not provided"}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 p-4">
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <MapPin size={16} />
                    Location
                  </div>
                  <p className="mt-2 font-semibold text-[#172B4D]">
                    {selectedReport.location || "Not provided"}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 p-4">
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <User size={16} />
                    Reporter ID
                  </div>
                  <p className="mt-2 break-all font-semibold text-[#172B4D]">
                    {selectedReport.reporter_id || "Not provided"}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-200 p-4">
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <CalendarDays size={16} />
                    Submitted
                  </div>
                  <p className="mt-2 font-semibold text-[#172B4D]">
                    {formatDate(selectedReport.created_at)}
                  </p>
                </div>
              </div>

              <div>
                <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
                  <FileText size={17} />
                  Report Description
                </div>

                <div className="rounded-xl bg-slate-50 p-5 text-sm leading-7 text-slate-700">
                  {selectedReport.description || "No description provided."}
                </div>
              </div>

              <div>
                <h3 className="mb-3 text-sm font-semibold text-[#172B4D]">
                  Contact Information
                </h3>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 p-4">
                    <div className="flex items-center gap-2 text-sm text-slate-500">
                      <User size={16} />
                      Contact Name
                    </div>
                    <p className="mt-2 font-medium text-[#172B4D]">
                      {selectedReport.contact_name || "Not provided"}
                    </p>
                  </div>

                  <div className="rounded-xl border border-slate-200 p-4">
                    <div className="flex items-center gap-2 text-sm text-slate-500">
                      <Phone size={16} />
                      Contact Phone
                    </div>
                    <p className="mt-2 font-medium text-[#172B4D]">
                      {selectedReport.contact_phone || "Not provided"}
                    </p>
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 p-4">
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <ShieldCheck size={16} />
                  Status Audit
                </div>

                <p className="mt-2 text-sm text-slate-700">
                  Last updated: {formatDate(selectedReport.status_updated_at)}
                </p>
              </div>

              {actionError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                  {actionError}
                </div>
              )}

              <div className="border-t border-slate-200 pt-5">
                <h3 className="mb-4 text-sm font-semibold text-[#172B4D]">
                  Update Report Status
                </h3>

                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={updatingStatus}
                    onClick={() => handleStatusUpdate("approved")}
                    className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    {updatingStatus ? "Updating..." : "Approve Report"}
                  </button>

                  <button
                    type="button"
                    disabled={updatingStatus}
                    onClick={() => handleStatusUpdate("rejected")}
                    className="rounded-lg bg-red-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
                  >
                    Reject Report
                  </button>

                  <button
                    type="button"
                    disabled={updatingStatus}
                    onClick={() => handleStatusUpdate("resolved")}
                    className="rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                  >
                    Resolve Report
                  </button>
                </div>

                <p className="mt-3 text-xs leading-5 text-slate-500">
                  Status changes are saved through the protected Admin API.
                  A confirmation will appear before each update.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
