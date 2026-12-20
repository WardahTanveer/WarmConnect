
const API_URL = process.env.NEXT_PUBLIC_API_URL;

const TOKEN_KEY = "warmconnect_token";

export async function apiRequest<T>(
  endpoint: string,
  options?: RequestInit,
  authenticated = false
): Promise<T> {
  if (!API_URL) {
    throw new Error("Backend API URL is not configured.");
  }

  const headers = new Headers(options?.headers);

  headers.set("Content-Type", "application/json");

  // Attach authentication token to protected API requests.
  if (authenticated) {
    if (typeof window === "undefined") {
      throw new Error("Authenticated API requests must run in the browser.");
    }

    const token = localStorage.getItem(TOKEN_KEY);

    if (!token || !token.trim()) {
      throw new Error("Authentication token missing. Please log in again.");
    }

    headers.set("Authorization", `Bearer ${token.trim()}`);
  }

  const baseUrl = API_URL.replace(/\/+$/, "");
  const path = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;

  const response = await fetch(`${baseUrl}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.message ||
        data?.error ||
        `API request failed: ${response.status}`
    );
  }

  return data as T;
}
