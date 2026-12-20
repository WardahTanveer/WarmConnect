
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  ClipboardList,
  Settings,
  HeartHandshake,
} from "lucide-react";

interface ReporterSidebarProps {
  onNavigate?: () => void;
}

const navigation = [
  {
    label: "OVERVIEW",
    items: [
      {
        name: "Dashboard",
        href: "/reporter",
        icon: LayoutDashboard,
      },
    ],
  },
  {
    label: "REPORTING",
    items: [
      {
        name: "Assistance Reports",
        href: "/reporter",
        icon: ClipboardList,
      },
    ],
  },
];

export default function ReporterSidebar({
  onNavigate,
}: ReporterSidebarProps) {
  const pathname = usePathname();

  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col bg-[#172B4D] text-white">
      {/* Brand */}
      <div className="flex h-20 items-center gap-3 border-b border-white/10 px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E98B45]">
          <HeartHandshake size={23} />
        </div>

        <div>
          <h1 className="text-lg font-bold tracking-wide">
            WarmConnect
          </h1>
          <p className="text-xs text-slate-300">
            Winter Relief Network
          </p>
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
                const active = pathname === item.href;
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

      {/* Footer */}
      <div className="border-t border-white/10 p-4">
        <Link
          href="/reporter"
          onClick={onNavigate}
          className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-300 hover:bg-white/10"
        >
          <Settings size={18} />
          Settings
        </Link>

        <div className="mt-3 flex items-center gap-2 rounded-lg bg-white/5 p-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#E98B45] font-semibold">
            R
          </div>

          <div>
            <p className="text-sm font-medium">
              Reporter Account
            </p>
            <p className="text-xs text-slate-400">
              Winter Relief Reporter
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}
