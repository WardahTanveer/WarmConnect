
"use client";

import { useState } from "react";
import type { ReactNode } from "react";

import {
  ClipboardList,
  Package,
  Truck,
  Users,
  X,
} from "lucide-react";

import AppSidebar from "./app-sidebar";
import AppHeader from "./app-header";
import StatCard from "../dashboard/stat-card";
import RecentActivity from "../dashboard/recent-activity";
import { BackendStatus } from "@/components/shared/backend-status";

interface DashboardShellProps {
  children?: ReactNode;
}

export default function DashboardShell({
  children,
}: DashboardShellProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="flex min-h-screen bg-[#F5F3EE]">
      {/* Desktop Sidebar */}
      <div className="hidden lg:block">
        <AppSidebar />
      </div>

      {/* Mobile Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          {/* Overlay */}
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={() => setMobileMenuOpen(false)}
            className="absolute inset-0 bg-black/50"
          />

          {/* Sidebar Panel */}
          <div className="absolute inset-y-0 left-0 w-64 max-w-[85vw] shadow-xl">
            <div className="relative h-full">
              <AppSidebar
                onNavigate={() => setMobileMenuOpen(false)}
              />

              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation"
                className="absolute right-3 top-4 z-10 rounded-lg bg-white/10 p-2 text-white hover:bg-white/20"
              >
                <X size={20} />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="min-w-0 flex-1">
        <AppHeader
          onMenuClick={() => setMobileMenuOpen(true)}
        />

        <div className="mx-auto max-w-[1600px] space-y-8 p-5 md:p-8">
          {/* Backend Status */}
          <div className="flex justify-end">
            <BackendStatus />
          </div>

          {/* Custom Page OR Default Dashboard */}
          {children ?? (
            <>
              {/* Welcome Section */}
              <section>
                <div className="mb-6">
                  <h1 className="text-2xl font-bold text-[#172B4D]">
                    Welcome to WarmConnect
                  </h1>

                  <p className="mt-2 text-sm text-slate-500">
                    Monitor winter relief needs, resources and deliveries.
                  </p>
                </div>

                {/* Dashboard Statistics */}
                <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                  <StatCard
                    title="Active Requests"
                    value="128"
                    description="Demo data · Across all shelters"
                    icon={ClipboardList}
                  />

                  <StatCard
                    title="Available Inventory"
                    value="2,450"
                    description="Demo data · Items available"
                    icon={Package}
                  />

                  <StatCard
                    title="Active Deliveries"
                    value="36"
                    description="Demo data · Currently in transit"
                    icon={Truck}
                  />

                  <StatCard
                    title="Active Volunteers"
                    value="84"
                    description="Demo data · Registered volunteers"
                    icon={Users}
                  />
                </div>
              </section>

              {/* Dashboard Overview */}
              <section className="grid gap-6 xl:grid-cols-[1fr_320px]">
                <RecentActivity />

                <div className="rounded-xl bg-[#172B4D] p-6 text-white shadow-sm">
                  <p className="text-sm text-slate-300">
                    Network status
                  </p>

                  <h3 className="mt-3 text-2xl font-bold">
                    Operations Overview
                  </h3>

                  <p className="mt-3 text-sm leading-6 text-slate-300">
                    The dashboard will provide a consolidated view of shelter
                    shortages, collection centre stock and delivery progress.
                  </p>

                  <div className="mt-7 rounded-lg bg-white/10 p-4">
                    <p className="text-xs text-slate-300">
                      Platform stage
                    </p>

                    <p className="mt-1 font-semibold">
                      Foundation setup
                    </p>
                  </div>
                </div>
              </section>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
