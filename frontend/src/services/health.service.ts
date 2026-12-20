
import { apiRequest } from "@/lib/api";

export interface HealthResponse {
  success: boolean;
  message: string;
  service: string;
  environment: string;
  timestamp: string;
}

export function getHealthStatus() {
  return apiRequest<HealthResponse>("/health");
}
