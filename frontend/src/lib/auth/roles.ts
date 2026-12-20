
export const USER_ROLES = {
  REPORTER: "REPORTER",
  SHELTER: "SHELTER",
  COLLECTION_CENTRE: "COLLECTION_CENTRE",
  VOLUNTEER: "VOLUNTEER",
  ADMIN: "ADMIN",
} as const;

export type UserRole = (typeof USER_ROLES)[keyof typeof USER_ROLES];

export type PublicRegistrationRole = Exclude<UserRole, "ADMIN">;

export const PUBLIC_REGISTRATION_ROLES: PublicRegistrationRole[] = [
  USER_ROLES.REPORTER,
  USER_ROLES.SHELTER,
  USER_ROLES.COLLECTION_CENTRE,
  USER_ROLES.VOLUNTEER,
];

export const ROLE_LABELS: Record<UserRole, string> = {
  REPORTER: "Reporter",
  SHELTER: "Shelter",
  COLLECTION_CENTRE: "Collection Centre",
  VOLUNTEER: "Volunteer",
  ADMIN: "Operations / Admin",
};

export const ROLE_DESCRIPTIONS: Record<UserRole, string> = {
  REPORTER: "Report winter relief needs in your area.",
  SHELTER: "Manage shelter needs, requests and deliveries.",
  COLLECTION_CENTRE: "Manage available stock and resource allocations.",
  VOLUNTEER: "Claim deliveries and coordinate relief distribution.",
  ADMIN: "Manage platform operations, approvals and users.",
};

export const ROLE_DASHBOARDS: Record<UserRole, string> = {
  REPORTER: "/reporter",
  SHELTER: "/shelter",
  COLLECTION_CENTRE: "/collection-centre",
  VOLUNTEER: "/volunteer",
  ADMIN: "/admin",
};
