// Service para los endpoints administrativos. Útil para mostrar al usuario
// si el modelo está entrenado y, opcionalmente, lanzar /admin/ingest /train.

import { apiRequest } from "./apiClient";
import type { AdminStats } from "../types/chat";

export function getStats(signal?: AbortSignal): Promise<AdminStats> {
  return apiRequest<AdminStats>("/admin/stats", { signal });
}

export function getHealth(signal?: AbortSignal): Promise<{ status: string }> {
  return apiRequest<{ status: string }>("/health", { signal });
}
