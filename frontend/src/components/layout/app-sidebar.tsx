
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  ClipboardList,
  Package,
  MapPin,
  Truck,
  Users,
  Settings,
  HeartHandshake,
} from "lucide-react";

interface AppSidebarProps {
  onNavigate?: () => void;
}

const navigation = [
  {
    label: "OVERVIEW",
    items: [
      { name: "Dashboard", href: "/admin", icon: LayoutDashboard },
    ],
  },
  {
    label: "OPERATIONS",
    items: [
      { name: "Assistance Reports", href: "/admin/reports", icon: ClipboardList },
      { name: "Shelter Requests", href: "/admin/shelter-requests", icon: HeartHandshake },
      { name: "Inventory", href: "/admin/inventory", icon: Package },
      { name: "Collection Centres", href: "/admin/centres", icon: MapPin },
    ],
  },
  {
    label: "LOGISTICS",
    items: [
      { name: "Allocations", href: "/admin/allocations", icon: Truck },
      { name: "Volunteers", href: "/admin/volunteers", icon: Users },
    ],
  },
];

export default function AppSidebar({ onNavigate }: AppSidebarProps) {
  const pathname = usePathname();

  function isActive(href: string) {
    if (href === "/admin") {
      return pathname === "/admin";
    }

    return pathname === href || pathname.startsWith(`${href}/`);
  }

  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col bg-[#172B4D] text-white">
      {/* Brand */}
      <div className="flex h-20 items-center gap-3 border-b border-white/10 px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E98B45]">
          <HeartHandshake size={23} />
        </div>

        <div>
          <h1 className="text-lg font-bold tracking-wide">WarmConnect</h1>
          <p className="text-xs text-slate-300">Winter Relief Network</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-7 overflow-y-auto px-4 py-7">
        {navigation.map((group) => (
          <div key={group.label}>
            <p className="mb-3 px-3 text-[10px] font-bold tracking-[0.18em] text-slate-400">
              {group.label}
            </p>

            <div className="space-y-1">
              {group.items.map((item) => {
                const active = isActive(item.href);
                const Icon = item.icon;

                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    onClick={onNavigate}
                    className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm transition ${
                      active
                        ? "bg-white/15 font-semibold text-white"
                        : "text-slate-300 hover:bg-white/10 hover:text-white"
                    }`}
                  >
                    <Icon size={18} />
                    {item.name}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Bottom Section */}
      <div className="border-t border-white/10 p-4">
        <Link
          href="/admin/settings"
          onClick={onNavigate}
          className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm transition ${
            isActive("/admin/settings")
              ? "bg-white/15 text-white"
              : "text-slate-300 hover:bg-white/10 hover:text-white"
          }`}
        >
          <Settings size={18} />
          Settings
        </Link>

        <div className="mt-3 flex items-center gap-2 rounded-lg bg-white/5 p-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#E98B45] font-semibold">
            A
          </div>

          <div>
            <p className="text-sm font-medium">Operations Team</p>
            <p className="text-xs text-slate-400">Administrator</p>
          </div>
        </div>
      </div>
    </aside>
  );
}
