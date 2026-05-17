"""Servicio de retrieval: construir índice + búsqueda cosine.

Como los embeddings ya vienen L2-normalizados del encoder, coseno = dot product.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch

from ..domain.chunk import Chunk
from ..ml.encoder import TextEncoder
from ..ml.tokenizer import WordTokenizer
from ..repositories.index_repository import IndexRepository


@dataclass
class IndexedSearchResult:
    score: float
    chunk: Chunk


class RetrievalService:
    def __init__(self, index_repo: IndexRepository, max_seq_len: int):
        self.index_repo = index_repo
        self.max_seq_len = max_seq_len
        self.embeddings: torch.Tensor | None = None
        self.chunks: list[Chunk] = []

    # --------------------------------------------------------- index build
    def build_index(
        self,
        model: TextEncoder,
        tokenizer: WordTokenizer,
        chunks: list[Chunk],
        batch_size: int = 32,
    ) -> None:
        model.eval()
        device = next(model.parameters()).device
        all_vecs: list[torch.Tensor] = []
        with torch.inference_mode():
            for start in range(0, len(chunks), batch_size):
                batch = chunks[start:start + batch_size]
                ids = [tokenizer.encode(c.text, self.max_seq_len) for c in batch]
                tensor = torch.tensor(ids, dtype=torch.long, device=device)
                vec = model(tensor)
                all_vecs.append(vec.detach().cpu())
        embeddings = torch.cat(all_vecs, dim=0) if all_vecs else torch.empty(0)
        self.embeddings = embeddings
        self.chunks = list(chunks)
        self.index_repo.save(embeddings, [c.chunk_id for c in chunks])

    def load_index(self, chunks: list[Chunk]) -> None:
        embeddings, saved_ids = self.index_repo.load()
        by_id = {c.chunk_id: c for c in chunks}
        try:
            ordered = [by_id[i] for i in saved_ids]
        except KeyError as e:
            raise RuntimeError(
                "El índice persistido referencia un chunk_id ausente; "
                "re-ejecuta /admin/ingest y /admin/train."
            ) from e
        self.embeddings = embeddings
        self.chunks = ordered

    # --------------------------------------------------------- query
    def is_ready(self) -> bool:
        return self.embeddings is not None and self.embeddings.numel() > 0

    def encode_query(
        self,
        text: str,
        model: TextEncoder,
        tokenizer: WordTokenizer,
    ) -> torch.Tensor:
        ids = tokenizer.encode(text, self.max_seq_len)
        tensor = torch.tensor([ids], dtype=torch.long, device=next(model.parameters()).device)
        with torch.inference_mode():
            return model(tensor)[0]

    def search(self, query_vec: torch.Tensor, top_k: int) -> list[IndexedSearchResult]:
        if self.embeddings is None or self.embeddings.numel() == 0:
            return []
        q = query_vec.to(self.embeddings.device).view(-1)
        scores = self.embeddings @ q
        k = min(top_k, scores.size(0))
        top = torch.topk(scores, k=k, largest=True)
        return [
            IndexedSearchResult(score=float(s), chunk=self.chunks[i])
            for s, i in zip(top.values.tolist(), top.indices.tolist())
        ]
