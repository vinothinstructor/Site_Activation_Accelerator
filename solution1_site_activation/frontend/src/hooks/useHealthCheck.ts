import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export type BackendStatus = "checking" | "ok" | "error";

export function useHealthCheck() {
  const [status, setStatus] = useState<BackendStatus>("checking");
  const [health, setHealth] = useState<{ status: string; llm_mode: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    api.checkHealth()
      .then((data) => {
        if (!cancelled) {
          setHealth(data);
          setStatus("ok");
        }
      })
      .catch(() => {
        if (!cancelled) setStatus("error");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return { status, health };
}
