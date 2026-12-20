
"use client";

import { useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { PublicRegistrationRole } from "@/lib/auth/roles";
import {
  UserRound,
  Building2,
  Package,
  Truck,
  ArrowRight,
  ShieldCheck,
} from "lucide-react";

import {
  PUBLIC_REGISTRATION_ROLES,
  ROLE_LABELS,
  ROLE_DESCRIPTIONS,
  USER_ROLES,
} from "@/lib/auth/roles";

import { registerUser } from "../../src/services/auth/auth.service";

const OrganizationLocationPicker = dynamic(
  () => import("@/components/location/OrganizationLocationPicker"),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-80 items-center justify-center rounded-xl bg-slate-100 text-sm text-slate-500">
        Loading location picker...
      </div>
    ),
  }
);

const ROLE_ICONS: Record<PublicRegistrationRole, typeof UserRound> = {
  REPORTER: UserRound,
  SHELTER: Building2,
  COLLECTION_CENTRE: Package,
  VOLUNTEER: Truck,
};

export default function RegisterPage() {
  const router = useRouter();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [organization, setOrganization] = useState("");
  const [address, setAddress] = useState("");
  const [latitude, setLatitude] = useState<number | null>(null);
  const [longitude, setLongitude] = useState<number | null>(null);
  const [locationConfirmed, setLocationConfirmed] = useState(false);

  const [role, setRole] = useState<PublicRegistrationRole>(
    USER_ROLES.REPORTER
  );

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  const requiresOrganization =
    role === USER_ROLES.SHELTER ||
    role === USER_ROLES.COLLECTION_CENTRE;

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setNotice("");

    if (name.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }

    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }

    if (!/^\d{7,15}$/.test(phone.trim())) {
      setError("Phone number must contain 7 to 15 digits.");
      return;
    }

    if (password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (requiresOrganization) {
      if (organization.trim().length < 2) {
        setError("Please enter your organization name.");
        return;
      }

      if (!address.trim()) {
        setError("Please enter your organization's address.");
        return;
      }

      if (latitude === null || longitude === null) {
        setError("Please select your organization's location on the map.");
        return;
      }

      if (!locationConfirmed) {
        setError("Please confirm your organization's actual location.");
        return;
      }
    }

    setLoading(true);

    try {
      await registerUser({
        name: name.trim(),
        email: email.trim(),
        phone: phone.trim(),
        password,
        role,
        ...(requiresOrganization && {
          organization_name: organization.trim(),
          address: address.trim(),
          latitude: latitude!,
          longitude: longitude!,
        }),
      });

      setNotice(
        "Account created successfully! Redirecting to login..."
      );

      router.push("/login");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Registration failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#F5F3EE] px-4 py-10">
      <div className="w-full max-w-3xl overflow-hidden rounded-2xl bg-white shadow-xl">
        {/* Header */}
        <div className="bg-[#172B4D] px-8 py-8 text-white">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-white/10 p-3">
              <ShieldCheck size={26} />
            </div>

            <div>
              <h1 className="text-2xl font-bold">
                Join WarmConnect
              </h1>

              <p className="mt-1 text-sm text-slate-300">
                Connect winter relief needs with available resources.
              </p>
            </div>
          </div>
        </div>

        {/* Registration Form */}
        <form onSubmit={handleSubmit} className="space-y-6 p-8">
          <div>
            <h2 className="text-lg font-semibold text-[#172B4D]">
              Create your account
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Choose the role that best describes how you will use WarmConnect.
            </p>
          </div>

          {/* Account Role */}
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Account role
            </label>

            <div className="grid gap-3 sm:grid-cols-2">
              {PUBLIC_REGISTRATION_ROLES.map((item) => {
                const Icon = ROLE_ICONS[item];

                return (
                  <button
                    key={item}
                    type="button"
                    disabled={loading}
                    onClick={() => setRole(item)}
                    className={`rounded-xl border p-4 text-left transition ${
                      role === item
                        ? "border-[#E98B45] bg-orange-50 ring-2 ring-[#E98B45]/20"
                        : "border-slate-200 hover:border-slate-400"
                    } disabled:cursor-not-allowed disabled:opacity-60`}
                  >
                    <div className="flex items-center gap-3">
                      <div className="rounded-lg bg-[#172B4D]/5 p-2 text-[#172B4D]">
                        <Icon size={20} />
                      </div>

                      <span className="font-semibold text-[#172B4D]">
                        {ROLE_LABELS[item]}
                      </span>
                    </div>

                    <p className="mt-3 text-xs leading-5 text-slate-500">
                      {ROLE_DESCRIPTIONS[item]}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Name and Email */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="fullName"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Full name
              </label>

              <input
                id="fullName"
                value={name}
                onChange={(e) => setName(e.target.value)}
                autoComplete="name"
                required
                disabled={loading}
                className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100 disabled:bg-slate-50"
                placeholder="Enter your full name"
              />
            </div>

            <div>
              <label
                htmlFor="email"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Email address
              </label>

              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                required
                disabled={loading}
                className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100 disabled:bg-slate-50"
                placeholder="you@example.com"
              />
            </div>
          </div>

          {/* Phone */}
          <div>
            <label
              htmlFor="phone"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Phone number
            </label>

            <input
              id="phone"
              type="tel"
              value={phone}
              onChange={(e) =>
                setPhone(e.target.value.replace(/\D/g, "").slice(0, 15))
              }
              autoComplete="tel"
              inputMode="numeric"
              maxLength={15}
              minLength={7}
              required
              disabled={loading}
              className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100 disabled:bg-slate-50"
              placeholder="Enter 7–15 digit phone number"
            />
          </div>

          {/* Organization */}
          {requiresOrganization && (
            <>
              <div>
                <label
                  htmlFor="organization"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  Organization name
                </label>

                <input
                  id="organization"
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  required
                  disabled={loading}
                  className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100 disabled:bg-slate-50"
                  placeholder="Enter shelter or collection centre name"
                />
              </div>

              <OrganizationLocationPicker
                address={address}
                onAddressChange={setAddress}
                latitude={latitude}
                longitude={longitude}
                onLocationChange={(lat, lon) => {
                  setLatitude(lat);
                  setLongitude(lon);
                }}
                locationConfirmed={locationConfirmed}
                onConfirmationChange={setLocationConfirmed}
                addressLabel="Organization Address"
                addressPlaceholder="Enter your organization's address"
                mapLabel="Pinpoint Your Organization"
                confirmationLabel="I confirm that the address and map marker represent my organization's actual location."
              />
            </>
          )}

          {/* Passwords */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="password"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Password
              </label>

              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password"
                minLength={8}
                required
                disabled={loading}
                className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100 disabled:bg-slate-50"
                placeholder="At least 8 characters"
              />
            </div>

            <div>
              <label
                htmlFor="confirmPassword"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Confirm password
              </label>

              <input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
                required
                disabled={loading}
                className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-[#E98B45] focus:ring-2 focus:ring-orange-100 disabled:bg-slate-50"
                placeholder="Re-enter your password"
              />
            </div>
          </div>

          {/* API Error */}
          {error && (
            <div
              role="alert"
              className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
            >
              {error}
            </div>
          )}

          {/* Success Notice */}
          {notice && (
            <div
              role="status"
              className="rounded-lg bg-blue-50 p-3 text-sm text-blue-700"
            >
              {notice}
            </div>
          )}

          {/* Submit */}
          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white transition hover:bg-[#d77932] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "Creating account..." : "Create account"}

            {!loading && <ArrowRight size={18} />}
          </button>

          {/* Login Link */}
          <p className="text-center text-sm text-slate-500">
            Already have an account?{" "}
            <Link
              href="/login"
              className="font-semibold text-[#172B4D] hover:underline"
            >
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </main>
  );
}
