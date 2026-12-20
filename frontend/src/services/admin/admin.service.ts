import { apiRequest } from "@/lib/api";

// --------------------------------------------------
// ADMIN OVERVIEW
// --------------------------------------------------

export interface AdminOverview {
  total_reports: number;
  pending_reports: number;
  approved_reports: number;
  rejected_reports: number;
  resolved_reports: number;
  high_urgency_reports: number;
  total_shelter_requests: number;
  total_users: number;
  total_collection_centres: number;
}

export interface AdminOverviewResponse {
  success: boolean;
  message: string;
  overview: AdminOverview;
}

// --------------------------------------------------
// ASSISTANCE REPORTS
// --------------------------------------------------

export interface AdminAssistanceReport {
  report_id: string;
  reporter_id: string;
  category: string;
  description: string;
  location: string;
  urgency: string;
  contact_name: string;
  contact_phone: string;
  created_at: string;
  status: string;
  status_updated_at?: string;
}

export interface AdminReportsResponse {
  success: boolean;
  message: string;
  total: number;
  reports: AdminAssistanceReport[];
}

export interface UpdateReportStatusResponse {
  success: boolean;
  message: string;
  report: AdminAssistanceReport;
}

// --------------------------------------------------
// USERS
// --------------------------------------------------

export interface AdminUser {
  user_id: string;
  name: string;
  email: string;
  role: string;
  is_active?: boolean;
  created_at?: string;
}

export interface AdminUsersResponse {
  success: boolean;
  message: string;
  total: number;
  users: AdminUser[];
}

export interface UpdateUserStatusResponse {
  success: boolean;
  message: string;
  user: AdminUser;
}

// --------------------------------------------------
// SHELTER REQUESTS
// --------------------------------------------------

export interface AdminShelterRequest {
  request_id: string;
  shelter_id: string;
  item_name: string;
  category: string;
  quantity: number;
  allocated_quantity: number;
  fulfilled_quantity: number;
  urgency: string;
  address?: string;
  latitude?: number | string;
  longitude?: number | string;
  status: "open" | "fulfilled" | string;
  created_at: string;
  source_report_id?: string;
}

export interface AdminShelterRequestsResponse {
  success: boolean;
  message: string;
  total: number;
  requests: AdminShelterRequest[];
}

// --------------------------------------------------
// API FUNCTIONS
// --------------------------------------------------

export async function getAdminOverview(): Promise<AdminOverviewResponse> {
  return apiRequest<AdminOverviewResponse>(
    "/admin/overview",
    undefined,
    true
  );
}

export async function getAllAdminReports(): Promise<AdminReportsResponse> {
  return apiRequest<AdminReportsResponse>(
    "/admin/reports",
    undefined,
    true
  );
}

export async function updateAdminReportStatus(
  reportId: string,
  status: "approved" | "rejected" | "resolved"
): Promise<UpdateReportStatusResponse> {
  return apiRequest<UpdateReportStatusResponse>(
    `/admin/reports/${encodeURIComponent(reportId)}/status`,
    {
      method: "PATCH",
      body: JSON.stringify({ status }),
    },
    true
  );
}

export async function getAllAdminUsers(): Promise<AdminUsersResponse> {
  return apiRequest<AdminUsersResponse>(
    "/admin/users",
    undefined,
    true
  );
}

export async function updateAdminUserStatus(
  userId: string,
  isActive: boolean
): Promise<UpdateUserStatusResponse> {
  return apiRequest<UpdateUserStatusResponse>(
    `/admin/users/${encodeURIComponent(userId)}/status`,
    {
      method: "PATCH",
      body: JSON.stringify({ is_active: isActive }),
    },
    true
  );
}

export async function getAllAdminShelterRequests(): Promise<AdminShelterRequestsResponse> {
  return apiRequest<AdminShelterRequestsResponse>(
    "/admin/shelter-requests",
    undefined,
    true
  );
}
