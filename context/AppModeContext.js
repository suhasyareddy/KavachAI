"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { checkBackendHealth } from "@/lib/api";

const AppModeContext = createContext(null);

const DEFAULT_MODE =
  process.env.NEXT_PUBLIC_DEFAULT_APP_MODE === "demo" ? "demo" : "live";

export function AppModeProvider({ children }) {
  const [mode, setMode] = useState(DEFAULT_MODE);
  const [backendStatus, setBackendStatus] = useState("idle"); // idle | checking | online | offline
  const activeChecksRef = useRef(0);
  const checkSeqRef = useRef(0);

  const recheckBackend = useCallback(async () => {
    const seq = ++checkSeqRef.current;
    activeChecksRef.current += 1;
    setBackendStatus("checking");
    try {
      const online = await checkBackendHealth();
      if (seq === checkSeqRef.current) {
        setBackendStatus(online ? "online" : "offline");
      }
      return online;
    } finally {
      activeChecksRef.current = Math.max(0, activeChecksRef.current - 1);
    }
  }, []);

  useEffect(() => {
    if (mode === "live") {
      recheckBackend();
    } else {
      checkSeqRef.current += 1;
      setBackendStatus("idle");
    }
  }, [mode, recheckBackend]);

  return (
    <AppModeContext.Provider
      value={{
        mode,
        setMode,
        backendStatus,
        recheckBackend,
      }}
    >
      {children}
    </AppModeContext.Provider>
  );
}

export function useAppMode() {
  const ctx = useContext(AppModeContext);
  if (!ctx) {
    throw new Error("useAppMode must be used inside AppModeProvider");
  }
  return ctx;
}
