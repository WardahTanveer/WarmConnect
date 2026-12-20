
"use client";

import Link from "next/link";
import {
  ShieldAlert,
  ArrowLeft,
  LogIn,
  Home,
} from "lucide-react";

export default function UnauthorizedPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-[#F5F3EE] px-4 py-10">
      <div className="w-full max-w-lg overflow-hidden rounded-2xl bg-white text-center shadow-xl">
        {/* Header */}
        <div className="bg-[#172B4D] px-8 py-10 text-white">
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-2xl bg-white/10">
            <ShieldAlert size={42} />
          </div>

          <h1 className="mt-5 text-2xl font-bold">
            Access Denied
          </h1>

          <p className="mt-2 text-sm text-slate-300">
            WarmConnect · Winter relief coordination
          </p>
        </div>

        {/* Content */}
        <div className="space-y-6 px-8 py-10">
          <div>
            <p className="text-lg font-semibold text-[#172B4D]">
              You don't have permission to access this page.
            </p>

            <p className="mt-3 text-sm leading-6 text-slate-500">
              Your account may not have the required role or access
              permissions. Please sign in with an authorized account
              or return to the dashboard.
            </p>
          </div>

          {/* Actions */}
          <div className="space-y-3">
            <Link
              href="/login"
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white transition hover:bg-[#d77932]"
            >
              <LogIn size={18} />
              Sign In
            </Link>

            <Link
              href="/"
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-200 px-5 py-3 font-semibold text-[#172B4D] transition hover:border-[#E98B45] hover:bg-orange-50"
            >
              <Home size={18} />
              Return to Home
            </Link>
          </div>

          <div className="border-t border-slate-100 pt-5">
            <p className="text-xs text-slate-400">
              If you believe this is a mistake, contact WarmConnect
              Operations.
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}
