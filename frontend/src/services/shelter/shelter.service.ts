
import { apiRequest } from "@/lib/api";

export type RequestUrgency =
  | "low"
  | "normal"
  | "medium"
  | "high"
  | "critical";

export type ShelterRequestStatus = "open" | "fulfilled";

export interface ShelterRequest {
  request_id: string;
  shelter_id: string;
  item_name: string;
  category: string;
  quantity: number;
  allocated_quantity: number;
  fulfilled_quantity: number;
  urgency: RequestUrgency;
  address: string;
  latitude: number;
  longitude: number;
  status: ShelterRequestStatus;
  created_at: string;
  source_report_id?: string | null;
}

export interface ApprovedReport {
  report_id: string;
  reporter_id: string;
  category: string;
  description: string;
  address: string;
  latitude: number;
  longitude: number;
  urgency: RequestUrgency;
  created_at: string;
  status: string;
}

interface ShelterRequestsResponse {
  success: boolean;
  message: string;
  count: number;
  requests: ShelterRequest[];
}

interface CreateShelterRequestResponse {
  success: boolean;
  message: string;
  request: ShelterRequest;
}

interface ApprovedReportsResponse {
  success: boolean;
  message: string;
  count: number;
  reports: ApprovedReport[];
}

export interface DeliveryConfirmationOTP {
  success: boolean;
  message: string;
  otp: string;
  expires_in: number;
}

export async function getShelterRequests() {
  return apiRequest<ShelterRequestsResponse>(
    "/shelter/requests",
    undefined,
    true
  );
}

export async function getApprovedReports() {
  return apiRequest<ApprovedReportsResponse>(
    "/shelter/approved-reports",
    undefined,
    true
  );
}

export async function createShelterRequest(payload: {
  item_name: string;
  category: string;
  quantity: number;
  urgency: RequestUrgency;
  address: string;
  latitude: number;
  longitude: number;
}) {
  return apiRequest<CreateShelterRequestResponse>(
    "/shelter/requests",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function createRequestFromReport(payload: {
  report_id: string;
  item_name: string;
  quantity: number;
}) {
  return apiRequest<CreateShelterRequestResponse>(
    "/shelter/requests/from-report",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function generateDeliveryConfirmationOTP(
  deliveryId: string
) {
  return apiRequest<DeliveryConfirmationOTP>(
    `/shelter/deliveries/${deliveryId}/confirmation-otp`,
    {
      method: "POST",
    },
    true
  );
}
