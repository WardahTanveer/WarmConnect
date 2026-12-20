"use client";

import { useState } from "react";
import { X } from "lucide-react";

import ReporterSidebar from "./reporter-sidebar";
import AppHeader from "./app-header";

interface ReporterDashboardShellProps {
  children: React.ReactNode;
}

export default function ReporterDashboardShell({
  children,
}: ReporterDashboardShellProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="flex h-screen overflow-hidden bg-[#F5F3EE]">
      {/* Desktop Sidebar */}
      <div className="hidden h-screen shrink-0 lg:block">
        <ReporterSidebar />
      </div>

      {/* Mobile Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={() => setMobileMenuOpen(false)}
            className="absolute inset-0 bg-black/50"
          />

          <div className="absolute inset-y-0 left-0 w-64 max-w-[85vw] shadow-xl">
            <div className="relative h-full">
              <ReporterSidebar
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
      <main className="flex h-screen min-w-0 flex-1 flex-col overflow-hidden">
        <AppHeader onMenuClick={() => setMobileMenuOpen(true)} />

        {/* Independently Scrollable Content */}
        <div className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto max-w-[1600px] space-y-8 p-5 md:p-8">
            {children}
          </div>
        </div>
      </main>
    </div>
  );
}
