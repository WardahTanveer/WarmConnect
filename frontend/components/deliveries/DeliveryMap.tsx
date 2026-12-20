
"use client";

import { useEffect, useMemo } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  useMap,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { Coordinates } from "@/types/delivery";

interface DeliveryMapProps {
  pickupCoordinates: Coordinates;
  deliveryCoordinates: Coordinates;
  pickupLocation: string;
  deliveryLocation: string;
  volunteerCoordinates?: Coordinates | null;
}

function FitMapBounds({
  positions,
}: {
  positions: [number, number][];
}) {
  const map = useMap();

  useEffect(() => {
    if (positions.length > 0) {
      map.fitBounds(positions, {
        padding: [35, 35],
        maxZoom: 15,
      });
    }
  }, [map, positions]);

  return null;
}

const pickupIcon = new L.Icon({
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

const deliveryIcon = new L.Icon({
  iconUrl:
    "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-red.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

const volunteerIcon = new L.Icon({
  iconUrl:
    "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-green.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

export default function DeliveryMap({
  pickupCoordinates,
  deliveryCoordinates,
  pickupLocation,
  deliveryLocation,
  volunteerCoordinates,
}: DeliveryMapProps) {
  const pickupPosition: [number, number] = [
    pickupCoordinates.latitude,
    pickupCoordinates.longitude,
  ];

  const deliveryPosition: [number, number] = [
    deliveryCoordinates.latitude,
    deliveryCoordinates.longitude,
  ];

  const volunteerPosition: [number, number] | null =
    volunteerCoordinates
      ? [
          volunteerCoordinates.latitude,
          volunteerCoordinates.longitude,
        ]
      : null;

  const positions = useMemo(
    () =>
      [
        pickupPosition,
        deliveryPosition,
        ...(volunteerPosition ? [volunteerPosition] : []),
      ] as [number, number][],
    [
      pickupCoordinates.latitude,
      pickupCoordinates.longitude,
      deliveryCoordinates.latitude,
      deliveryCoordinates.longitude,
      volunteerCoordinates?.latitude,
      volunteerCoordinates?.longitude,
    ]
  );

  return (
    <div className="space-y-3">
      <h3 className="font-semibold text-[#172B4D]">Delivery Route</h3>

      <div className="h-64 overflow-hidden rounded-xl border border-slate-200">
        <MapContainer
          bounds={positions}
          scrollWheelZoom={false}
          className="h-full w-full"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <FitMapBounds positions={positions} />

          <Marker position={pickupPosition} icon={pickupIcon}>
            <Popup>Pickup: {pickupLocation}</Popup>
          </Marker>

          <Marker position={deliveryPosition} icon={deliveryIcon}>
            <Popup>Destination: {deliveryLocation}</Popup>
          </Marker>

          {volunteerPosition && (
            <Marker position={volunteerPosition} icon={volunteerIcon}>
              <Popup>Your Current Location</Popup>
            </Marker>
          )}
        </MapContainer>
      </div>

      <div className="flex flex-wrap gap-4 text-xs text-slate-600">
        <span className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-blue-600" />
          Collection Centre
        </span>

        <span className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-red-600" />
          Shelter / Destination
        </span>

        <span className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-green-600" />
          Your Location
        </span>
      </div>
    </div>
  );
}
