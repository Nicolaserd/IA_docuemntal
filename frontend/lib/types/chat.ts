// Tipos compartidos del dominio chat — espejo de los Pydantic del backend.

export type Role = "user" | "assistant";

export interface ChatMessage {
  role: Role;
  text: string;
}

export interface SourceHit {
  score: number;
  procedure_code: string | null;
  procedure_title: string | null;
  document_code: string | null;
  document_name: string | null;
  document_type: string | null;
  version: string | null;
  source_file: string;
  chunk_index: number;
  text: string;
  url: string | null;
}

export interface ChatResponse {
  reply: string;
  hits: SourceHit[];
  in_domain: boolean;
  note: string | null;
}

export interface ChatRequest {
  messages: ChatMessage[];
  top_k?: number;
}

// UI-side: cada turno del chat (incluye id local + status + fuentes asociadas)
export interface UiMessage extends ChatMessage {
  id: string;
  status?: "sending" | "ok" | "error";
  hits?: SourceHit[];
  inDomain?: boolean;
  note?: string | null;
  error?: string;
}

export interface AdminStats {
  ingested: boolean;
  trained: boolean;
  num_chunks: number;
  num_documents: number;
  vocab_size: number;
  embedding_dim: number;
  artifacts_dir: string;
}
