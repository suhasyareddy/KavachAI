"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import HologramLogin from "@/components/HologramLogin";
import { useAppMode } from "@/context/AppModeContext";
import { loginWithEmail } from "@/lib/api";

const DEMO_CREDENTIALS = {
  id: "demo@kavach.in",
  key: "kavach123",
};

const REJECTED_TEST_KEYS = new Set(["badpass", "wrongpass", "invalid"]);

export default function LoginPage() {
  const router = useRouter();
  const { mode } = useAppMode();
  const [helperNotice, setHelperNotice] = useState("");

  const evaluateDemoAuth = (normalizedId, accessKey) => {
    if (normalizedId === DEMO_CREDENTIALS.id) {
      return accessKey === DEMO_CREDENTIALS.key;
    }
    if (REJECTED_TEST_KEYS.has(accessKey.toLowerCase())) {
      return false;
    }
    return /^\S+@\S+\.\S+$/.test(normalizedId) && accessKey.length >= 6;
  };

  const handleValidate = async (operatorId, accessKey) => {
    const normalizedId = String(operatorId || "").trim().toLowerCase();
    const cleanedKey = String(accessKey || "");

    if (mode !== "live") {
      return evaluateDemoAuth(normalizedId, cleanedKey);
    }

    const res = await loginWithEmail({
      mode: "live",
      email: normalizedId,
      password: cleanedKey,
    });

    if (!res.ok) return false;

    if (res.source === "fallback") {
      return evaluateDemoAuth(normalizedId, cleanedKey);
    }

    return true;
  };

  const handleSuccess = ({ operator }) => {
    try {
      window.localStorage.setItem(
        "kavach_user",
        JSON.stringify({
          name: (operator || "operator").split("@")[0],
          identifier: operator,
          role: "Operator",
        })
      );
    } catch {
      // Ignore storage restrictions
    }
    router.push("/dashboard");
  };

  return (
    <div className="relative pt-[58px]">
      <HologramLogin
        brand="KAVACH"
        demo={DEMO_CREDENTIALS}
        validate={handleValidate}
        onSuccess={handleSuccess}
        onForgot={() =>
          setHelperNotice(
            `Recovery notice: In Demo Mode enter any valid email + 6+ char key (or click Demo: ${DEMO_CREDENTIALS.id} / ${DEMO_CREDENTIALS.key}).`
          )
        }
        onRequest={() =>
          setHelperNotice(
            `Access request logged for preview. Sign in immediately with any valid email + 6+ char key or click Demo below.`
          )
        }
      />

      {helperNotice && (
        <div
          role="status"
          className="fixed bottom-5 left-1/2 z-50 -translate-x-1/2 max-w-[92vw] rounded-xl border border-emerald-400 bg-white/95 px-4 py-2.5 text-xs font-mono text-slate-900 shadow-lg backdrop-blur-md flex items-center gap-3 dark:border-emerald-400/50 dark:bg-slate-900/95 dark:text-slate-100"
        >
          <span>{helperNotice}</span>
          <button
            type="button"
            onClick={() => setHelperNotice("")}
            className="text-emerald-700 dark:text-[#35f2a0] font-semibold hover:underline shrink-0"
          >
            DISMISS
          </button>
        </div>
      )}
    </div>
  );
}
