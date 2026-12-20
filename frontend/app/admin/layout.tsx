import type { ReactNode } from "react";
import ProtectedRoute from "../../components/auth/protected-route";
import { USER_ROLES } from "../../src/lib/auth/roles";
import DashboardShell from "@/components/layout/dashboard-shell";

export default function AdminLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <ProtectedRoute allowedRoles={[USER_ROLES.ADMIN]}>
      <DashboardShell>{children}</DashboardShell>
    </ProtectedRoute>
  );
}