
"use client";

import { useEffect, useState } from "react";
import { Activity, AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { getHealthStatus } from "@/services/health.service";

type Status = "checking" | "connected" | "disconnected";

export function BackendStatus() {
  const [status, setStatus] = useState<Status>("checking");
  const [message, setMessage] = useState("Checking backend connection...");

  useEffect(() => {
    let active = true;

    async function checkBackend() {
      try {
        const response = await getHealthStatus();

        if (active && response.success) {
          setStatus("connected");
          setMessage("Backend connected");
        } else if (active) {
          setStatus("disconnected");
          setMessage("Unexpected backend response");
        }
      } catch {
        if (active) {
          setStatus("disconnected");
          setMessage("Backend unavailable");
        }
      }
    }

    checkBackend();

    return () => {
      active = false;
    };
  }, []);

  const config = {
    checking: {
      icon: Loader2,
      className: "text-amber-600",
    },
    connected: {
      icon: CheckCircle2,
      className: "text-green-600",
    },
    disconnected: {
      icon: AlertCircle,
      className: "text-red-600",
    },
  };

  const Icon = config[status].icon;

  return (
    <div className="flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm">
      <Icon
        size={16}
        className={`${config[status].className} ${
          status === "checking" ? "animate-spin" : ""
        }`}
      />
      <span className="text-gray-700">{message}</span>
    </div>
  );
}
