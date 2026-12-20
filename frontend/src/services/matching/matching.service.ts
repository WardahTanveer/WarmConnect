
import { apiRequest } from "@/lib/api";

export interface ShelterRequest {
  request_id: string;
  shelter_id: string;
  item_name: string;
  category: string;
  quantity: number;
  allocated_quantity: number;
  fulfilled_quantity: number;
  urgency: "low" | "normal" | "medium" | "high" | "critical";
  address: string;
  latitude: number;
  longitude: number;
  status: string;
  created_at: string;
  source_report_id?: string;
}

export interface RequestMatch {
  request: ShelterRequest;
  available_quantity: number;
  requested_quantity: number;
  match_status: "full" | "partial" | "unavailable";
}

interface MatchingResponse {
  success: boolean;
  message: string;
  count: number;
  matches: RequestMatch[];
}

export async function getRequestMatches() {
  return apiRequest<MatchingResponse>(
    "/collection-centre/requests/matches",
    undefined,
    true
  );
}
