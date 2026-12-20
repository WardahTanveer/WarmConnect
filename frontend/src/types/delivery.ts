export type DeliveryStatus =
  | "Available"
  | "Claimed"
  | "Picked Up"
  | "In Transit"
  | "Delivered";

export type Coordinates = {
  latitude: number;
  longitude: number;
};

export type Delivery = {
  id: string;
  shelter: string;
  centre: string;
  item: string;
  quantity: number;
  pickupLocation: string;
  deliveryLocation: string;
  pickupCoordinates?: Coordinates;
  deliveryCoordinates?: Coordinates;
  urgency?: "Normal" | "Urgent";
  date: string;
  status: DeliveryStatus;
  volunteer?: string;
};