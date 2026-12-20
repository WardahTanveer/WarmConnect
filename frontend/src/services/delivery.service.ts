import { apiRequest } from "@/lib/api";

interface CreateDeliveryResponse {
  success: boolean;
  message: string;
  delivery: {
    delivery_id: string;
    status: string;
    created_at: string;
    updated_at: string;
  };
}

export async function createDelivery(allocation_ids: string[]) {
  return apiRequest<CreateDeliveryResponse>(
    "/collection-centre/deliveries",
    {
      method: "POST",
      body: JSON.stringify({ allocation_ids }),
    },
    true
  );
}