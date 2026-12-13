"use client";

import React, { createContext, useCallback, useContext, useRef, useState } from "react";
import AppLoader from "@/components/AppLoader";

const LoadingContext = createContext(null);

/**
 * Global concurrent-request loading coordinator.
 * Tracks active page-level tasks via an internal Map so overlapping requests
 * keep the full-screen ProcessingUnit visible until every concurrent task resolves.
 */
export function LoadingProvider({ children }) {
  const activeTasksRef = useRef(new Map());
  const [activeState, setActiveState] = useState({ count: 0, label: "" });

  const syncState = useCallback(() => {
    const entries = Array.from(activeTasksRef.current.values());
    setActiveState({
      count: entries.length,
      label: entries[entries.length - 1] || "Processing...",
    });
  }, []);

  const beginLoading = useCallback(
    (key, label = "Synchronizing threat telemetry...") => {
      const taskKey = key || Symbol("loading-task");
      activeTasksRef.current.set(taskKey, label);
      syncState();
      return taskKey;
    },
    [syncState]
  );

  const endLoading = useCallback(
    (taskKey) => {
      if (activeTasksRef.current.has(taskKey)) {
        activeTasksRef.current.delete(taskKey);
        syncState();
      }
    },
    [syncState]
  );

  const trackPromise = useCallback(
    async (promiseOrFn, label = "Processing...") => {
      const token = beginLoading(Symbol("tracked"), label);
      try {
        const result =
          typeof promiseOrFn === "function" ? await promiseOrFn() : await promiseOrFn;
        return result;
      } finally {
        endLoading(token);
      }
    },
    [beginLoading, endLoading]
  );

  return (
    <LoadingContext.Provider
      value={{
        isPageLoading: activeState.count > 0,
        activeCount: activeState.count,
        beginLoading,
        endLoading,
        trackPromise,
      }}
    >
      {children}
      {activeState.count > 0 && (
        <AppLoader variant="fullscreen" label={activeState.label} />
      )}
    </LoadingContext.Provider>
  );
}

export function useLoading() {
  const ctx = useContext(LoadingContext);
  if (!ctx) {
    throw new Error("useLoading must be used inside LoadingProvider");
  }
  return ctx;
}
