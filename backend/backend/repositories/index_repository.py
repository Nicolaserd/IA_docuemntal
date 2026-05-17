"""Persistencia del índice de embeddings."""
from __future__ import annotations

from pathlib import Path

import torch


class IndexRepository:
    def __init__(self, path: Path):
        self.path = Path(path)

    def exists(self) -> bool:
        return self.path.exists()

    def save(self, embeddings: torch.Tensor, chunk_ids: list[str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"embeddings": embeddings.cpu(), "chunk_ids": list(chunk_ids)}, self.path)

    def load(self) -> tuple[torch.Tensor, list[str]]:
        payload = torch.load(self.path, map_location="cpu", weights_only=False)
        return payload["embeddings"], list(payload["chunk_ids"])
