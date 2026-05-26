import { useMemo } from "react";
import type { SiteSelectionResult } from "@/lib/types";

const STORAGE_KEY_PREFIX = "activation_";

export function storeActivationResult(id: string, result: SiteSelectionResult): void {
  try {
    sessionStorage.setItem(`${STORAGE_KEY_PREFIX}${id}`, JSON.stringify(result));
  } catch {
    // sessionStorage unavailable (private browsing edge case) — ignore
  }
}

export function useActivationResult(id: string | undefined): SiteSelectionResult | null {
  return useMemo(() => {
    if (!id) return null;
    try {
      const raw = sessionStorage.getItem(`${STORAGE_KEY_PREFIX}${id}`);
      if (!raw) return null;
      return JSON.parse(raw) as SiteSelectionResult;
    } catch {
      return null;
    }
  }, [id]);
}
