import { apiRequest } from "@/lib/api";

export interface Allocation {
  allocation_id: string;
  delivery_id: string;
  request_id: string;
  inventory_id: string;
  centre_id: string;
  shelter_id: string;
  item_name: string;
  category: string;
  quantity: number;
  status: string;
  created_at: string;
}

interface AllocationResponse {
  success: boolean;
  allocations: Allocation[];
}

interface SingleAllocationResponse {
  success: boolean;
  message: string;
  allocation: Allocation;
}

interface ActionResponse {
  success: boolean;
  message: string;
}

export async function getAllocations() {
  return apiRequest<AllocationResponse>(
    "/collection-centre/allocations",
    undefined,
    true
  );
}

export async function createAllocation(payload: {
  request_id: string;
  inventory_id: string;
  quantity: number;
}) {
  return apiRequest<SingleAllocationResponse>(
    "/collection-centre/allocations",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function cancelAllocation(allocation_id: string) {
  return apiRequest<ActionResponse>(
    "/collection-centre/allocations",
    {
      method: "PATCH",
      body: JSON.stringify({ allocation_id }),
    },
    true
  );
}