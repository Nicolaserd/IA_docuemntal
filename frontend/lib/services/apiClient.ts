// Cliente HTTP minimalista: una sola fuente de verdad para la URL del backend,
// timeouts, parseo JSON y errores estandarizados.

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ??
  "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public payload?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { method = "GET", body, signal, timeoutMs = 60_000 } = options;
  const url = `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  // si el caller pasa su propio signal, lo encadenamos
  signal?.addEventListener("abort", () => controller.abort());

  try {
    const res = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    const text = await res.text();
    const payload = text ? safeJson(text) : null;
    if (!res.ok) {
      throw new ApiError(formatDetail(payload, res.statusText), res.status, payload);
    }
    return payload as T;
  } finally {
    clearTimeout(timeoutId);
  }
}

function safeJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

// FastAPI devuelve `detail` como string en HTTPException y como
// list[ValidationError] en errores 422. Sin esto, los validation errors
// se renderizan como "[object Object]".
function formatDetail(payload: unknown, fallback: string): string {
  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = (payload as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((d) => {
          if (d && typeof d === "object") {
            const obj = d as { msg?: unknown; loc?: unknown };
            const loc = Array.isArray(obj.loc) ? obj.loc.join(".") : "";
            const msg = typeof obj.msg === "string" ? obj.msg : JSON.stringify(d);
            return loc ? `${loc}: ${msg}` : msg;
          }
          return JSON.stringify(d);
        })
        .join("; ");
    }
    return JSON.stringify(detail);
  }
  if (typeof payload === "string") return payload;
  return fallback;
}

export const apiBaseUrl = API_BASE_URL;
