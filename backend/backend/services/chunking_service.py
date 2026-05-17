"""Servicio de chunking: sliding window por palabras con overlap."""
from __future__ import annotations

from ..domain.chunk import Chunk
from ..domain.document import RawDocument


def _split_words(text: str, size: int, overlap: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    if len(words) <= size:
        return [" ".join(words)]
    chunks: list[str] = []
    step = max(1, size - overlap)
    for start in range(0, len(words), step):
        window = words[start:start + size]
        if not window:
            break
        chunks.append(" ".join(window))
        if start + size >= len(words):
            break
    return chunks


class ChunkingService:
    def __init__(self, chunk_size: int, overlap: int, min_chunk_words: int):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_chunk_words = min_chunk_words

    def chunk(self, docs: list[RawDocument]) -> list[Chunk]:
        out: list[Chunk] = []
        counter = 0
        for doc in docs:
            pieces = _split_words(doc.text, self.chunk_size, self.overlap)
            for i, piece in enumerate(pieces):
                if len(piece.split()) < self.min_chunk_words and len(pieces) > 1:
                    continue
                out.append(
                    Chunk(
                        chunk_id=f"chk_{counter:06d}",
                        text=piece,
                        chunk_index=i,
                        source_file=doc.source_file,
                        kind=doc.kind,
                        procedure_code=doc.procedure_code,
                        procedure_title=doc.procedure_title,
                        document_code=doc.document_code,
                        document_name=doc.document_name,
                        document_type=doc.document_type,
                        version=doc.version,
                        url=doc.url,
                        extra=dict(doc.extra),
                    )
                )
                counter += 1
        return out
