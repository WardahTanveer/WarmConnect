
import { apiRequest } from "@/lib/api";

export interface InventoryItem {
  inventory_id: string;
  centre_id: string;
  item_name: string;
  category: string;
  quantity: number;
  allocated_quantity: number;
  dispatched_quantity: number;
  available_quantity: number;
  created_at: string;
  updated_at?: string;
  low_stock?: boolean;
  condition: "new" | "good" | "used";
  address?: string;
  latitude?: number;
  longitude?: number;
}

interface InventoryResponse {
  success: boolean;
  inventory: InventoryItem[];
}

interface SingleInventoryResponse {
  success: boolean;
  inventory: InventoryItem;
}

export async function getInventory() {
  return apiRequest<InventoryResponse>(
    "/collection-centre/inventory",
    undefined,
    true
  );
}

export async function addInventoryItem(payload: {
  item_name: string;
  category: string;
  quantity: number;
  condition: "new" | "good" | "used";
  address: string;
  latitude: number;
  longitude: number;
}) {
  return apiRequest<SingleInventoryResponse>(
    "/collection-centre/inventory",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function adjustInventory(
  inventory_id: string,
  adjustment: number
) {
  return apiRequest<SingleInventoryResponse>(
    "/collection-centre/inventory",
    {
      method: "PATCH",
      body: JSON.stringify({
        inventory_id,
        adjustment,
      }),
    },
    true
  );
}
