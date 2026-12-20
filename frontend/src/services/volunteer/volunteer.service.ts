
import { apiRequest } from "@/lib/api";

export interface Coordinates {
  latitude: number;
  longitude: number;
}

export interface DeliveryLocation extends Coordinates {
  address?: string;
  name?: string;
  centre_id?: string;
  shelter_id?: string;
}

export interface DeliveryAllocation {
  allocation_id: string;
  quantity: number;
  status: string;
  created_at: string;
  inventory?: {
    inventory_id: string;
    item_name: string;
    category: string;
    condition?: string;
    address?: string;
    latitude?: number;
    longitude?: number;
  };
  request?: {
    request_id: string;
    item_name: string;
    category: string;
    urgency?: string;
    address?: string;
    latitude?: number;
    longitude?: number;
  };
}

export interface Delivery {
  delivery_id: string;
  volunteer_id?: string | null;
  allocation_id?: string;
  request_id?: string;
  centre_id?: string;
  shelter_id?: string;
  item_name?: string;
  category?: string;
  quantity?: number;
  delivery_address?: string;
  urgency?: string;
  status: string;
  created_at: string;
  claimed_at?: string;
  updated_at?: string;
  allocations?: DeliveryAllocation[];
  source_collection_centre?: DeliveryLocation | null;
  destination_shelter?: DeliveryLocation | null;
}

interface DeliveriesResponse {
  success: boolean;
  deliveries: Delivery[];
}

interface DeliveryResponse {
  success: boolean;
  message: string;
  delivery: Delivery;
}

export async function getAvailableDeliveries() {
  const response = await apiRequest<DeliveriesResponse>(
    "/volunteer/deliveries/available",
    undefined,
    true
  );

  return response.deliveries;
}

export async function getMyDeliveries() {
  const response = await apiRequest<DeliveriesResponse>(
    "/volunteer/deliveries/mine",
    undefined,
    true
  );

  return response.deliveries;
}

export async function claimDelivery(deliveryId: string) {
  const response = await apiRequest<DeliveryResponse>(
    `/volunteer/deliveries/${deliveryId}/claim`,
    { method: "POST" },
    true
  );

  return response.delivery;
}

export async function releaseDelivery(deliveryId: string) {
  const response = await apiRequest<DeliveryResponse>(
    `/volunteer/deliveries/${deliveryId}/release`,
    { method: "POST" },
    true
  );

  return response.delivery;
}

export async function updateDeliveryStatus(
  deliveryId: string,
  status: "picked_up" | "in_transit"
) {
  const response = await apiRequest<DeliveryResponse>(
    `/volunteer/deliveries/${deliveryId}/status`,
    {
      method: "POST",
      body: JSON.stringify({ status }),
    },
    true
  );

  return response.delivery;
}

export async function updateDeliveryLocation(
  deliveryId: string,
  coordinates: Coordinates
) {
  return apiRequest<{ success: boolean; message?: string }>(
    `/volunteer/deliveries/${deliveryId}/location`,
    {
      method: "POST",
      body: JSON.stringify(coordinates),
    },
    true
  );
}

export async function confirmDeliveryReceipt(
  deliveryId: string,
  otp: string
) {
  const response = await apiRequest<DeliveryResponse>(
    `/volunteer/deliveries/${deliveryId}/confirm-receipt`,
    {
      method: "POST",
      body: JSON.stringify({ otp }),
    },
    true
  );

  return response.delivery;
}
