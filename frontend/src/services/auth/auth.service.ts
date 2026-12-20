import { apiRequest } from "@/lib/api";
import type {
  PublicRegistrationRole,
  UserRole,
} from "@/lib/auth/roles";

export interface AuthUser {
  user_id: string;
  name: string;
  email: string;
  phone?: string;
  role: UserRole;
  created_at?: string;
  is_active?: boolean;
}

interface AuthResponse {
  success: boolean;
  message: string;
  access_token?: string;
  token_type?: string;
  user: {
    user_id: string;
    name: string;
    email: string;
    phone?: string;
    role: string;
    created_at?: string;
    is_active?: boolean;
  };
}

interface RegistrationPayload {
  name: string;
  email: string;
  password: string;
  phone: string;
  role: PublicRegistrationRole;
  organization_name?: string;
  address?: string;
  latitude?: number;
  longitude?: number;
}

function normalizeUser(user: AuthResponse["user"]): AuthUser {
  return {
    ...user,
    role: user.role.toUpperCase() as UserRole,
  };
}

export async function registerUser(payload: RegistrationPayload) {
  const isOrganization =
    payload.role === "SHELTER" ||
    payload.role === "COLLECTION_CENTRE";

  return apiRequest<AuthResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify({
      name: payload.name,
      email: payload.email,
      password: payload.password,
      phone: payload.phone,
      role: payload.role.toLowerCase(),
      ...(isOrganization && {
        organization_name: payload.organization_name,
        address: payload.address,
        latitude: payload.latitude,
        longitude: payload.longitude,
      }),
    }),
  });
}

export async function loginUser(payload: {
  email: string;
  password: string;
}) {
  const response = await apiRequest<AuthResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.access_token) {
    throw new Error("Backend did not return an access token.");
  }

  localStorage.setItem("warmconnect_token", response.access_token);

  return {
    ...response,
    user: normalizeUser(response.user),
  };
}

export async function getCurrentUser() {
  const response = await apiRequest<{
    success: boolean;
    user: AuthResponse["user"];
  }>("/auth/me", undefined, true);

  return normalizeUser(response.user);
}

export function logoutUser() {
  localStorage.removeItem("warmconnect_token");
}
