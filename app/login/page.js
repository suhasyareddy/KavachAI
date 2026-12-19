"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import HologramLogin from "@/components/HologramLogin";
import { useAppMode } from "@/context/AppModeContext";
import { loginWithEmail } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const { mode } = useAppMode();
  const [helperNotice, setHelperNotice] = useState(
    "Demo UI Preview Only: Account login & SMS OTP are disabled because no user database or server session verification is configured. All KavachAI features work openly without signing in."
  );

  const handleValidate = async (operatorId, accessKey) => {
    const normalizedId = String(operatorId || "").trim().toLowerCase();
    const cleanedKey = String(accessKey || "");

    const res = await loginWithEmail({
      mode,
      email: normalizedId,
      password: cleanedKey,
    });

    if (!res.ok) {
      return {
        ok: false,
        error:
          res.error ||
          "Authentication is disabled in this preview (no session verification). Use KavachAI without login.",
      };
    }

    return { ok: true };
  };

  return (
    <div className="relative pt-[58px]">
      <HologramLogin
        brand="KAVACH"
        demo={null}
        demoOnlyNotice="Demo UI Preview Only: Real authentication & verified server sessions are disabled. No login is required to use KavachAI."
        onGuestContinue={() => router.push("/")}
        validate={handleValidate}
        onSuccess={() => router.push("/dashboard")}
        onForgot={() =>
          setHelperNotice(
            "Authentication disabled in preview: there are no active operator credentials or password resets. Continue directly to the Scanner."
          )
        }
        onRequest={() =>
          setHelperNotice(
            "KavachAI is open-access for citizens—no account or OTP verification is needed."
          )
        }
      />

      {helperNotice && (
        <div
          role="status"
          className="fixed bottom-5 left-1/2 z-50 -translate-x-1/2 max-w-[92vw] rounded-xl border border-amber-400 bg-white/95 px-4 py-2.5 text-xs font-mono text-slate-900 shadow-lg backdrop-blur-md flex items-center gap-3 dark:border-amber-400/50 dark:bg-slate-900/95 dark:text-slate-100"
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
