import { apiRequest } from "@/lib/api";

export interface AssistanceReport {
  report_id: string;
  reporter_id: string;
  category: string;
  description: string;
  address: string;
  latitude: number;
  longitude: number;
  urgency: string;
  created_at: string;
  status: string;
}

interface ReportsResponse {
  success: boolean;
  message: string;
  count?: number;
  reports?: AssistanceReport[];
  report?: AssistanceReport;
}

export interface CreateReportPayload {
  category: string;
  description: string;
  address: string;
  latitude: number;
  longitude: number;
  urgency: string;
}

export async function getMyReports(): Promise<AssistanceReport[]> {
  const response = await apiRequest<ReportsResponse>(
    "/reports/my",
    { method: "GET" },
    true
  );
  return response.reports ?? [];
}

export async function createReport(
  payload: CreateReportPayload
): Promise<AssistanceReport> {
  const response = await apiRequest<ReportsResponse>(
    "/reports",
    { method: "POST", body: JSON.stringify(payload) },
    true
  );
  if (!response.report) {
    throw new Error("Report was created, but the API returned no report data.");
  }
  return response.report;
}

export async function getReport(reportId: string): Promise<AssistanceReport> {
  const response = await apiRequest<ReportsResponse>(
    `/reports/${encodeURIComponent(reportId)}`,
    { method: "GET" },
    true
  );
  if (!response.report) {
    throw new Error("Report details were not returned.");
  }
  return response.report;
}

export async function updateReport(
  reportId: string,
  payload: Partial<CreateReportPayload>
): Promise<AssistanceReport> {
  const response = await apiRequest<ReportsResponse>(
    `/reports/${encodeURIComponent(reportId)}`,
    { method: "PATCH", body: JSON.stringify(payload) },
    true
  );
  if (!response.report) {
    throw new Error("Updated report data was not returned.");
  }
  return response.report;
}
