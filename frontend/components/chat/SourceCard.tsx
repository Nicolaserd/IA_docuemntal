// Tarjeta que muestra un chunk-fuente recuperado por el retrieval.

import type { SourceHit } from "@/lib/types/chat";

interface Props {
  hit: SourceHit;
  rank: number;
}

function formatScore(score: number): string {
  return score.toFixed(3);
}

export function SourceCard({ hit, rank }: Props) {
  const title =
    hit.procedure_title?.replace(/_/g, " ") ??
    hit.procedure_code ??
    hit.document_name ??
    hit.source_file;
  return (
    <div className="rounded-md border border-slate-200 bg-white p-3 text-xs text-slate-700 shadow-sm">
      <div className="mb-1 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
            #{rank}
          </span>
          {hit.procedure_code && (
            <span className="rounded bg-brand-100 px-1.5 py-0.5 font-mono text-[10px] text-brand-900">
              {hit.procedure_code}
            </span>
          )}
          {hit.document_code && (
            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-700">
              {hit.document_code}
            </span>
          )}
          {hit.version && (
            <span className="text-[10px] text-slate-500">v{hit.version}</span>
          )}
        </div>
        <span className="font-mono text-[10px] text-slate-500">
          score {formatScore(hit.score)}
        </span>
      </div>
      <div className="mb-1 truncate font-medium text-slate-900" title={title}>
        {title}
      </div>
      <p className="line-clamp-3 whitespace-pre-wrap text-slate-700">
        {hit.text}
      </p>
      <div className="mt-2 flex items-center justify-between text-[10px] text-slate-500">
        <span className="truncate" title={hit.source_file}>
          {hit.source_file}
        </span>
        {hit.url && (
          <a
            href={hit.url}
            target="_blank"
            rel="noreferrer"
            className="text-brand-600 hover:underline"
          >
            abrir fuente ↗
          </a>
        )}
      </div>
    </div>
  );
}
