"""Persistencia de chunks en JSON."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from ..domain.chunk import Chunk


class ChunkRepository:
    def __init__(self, path: Path):
        self.path = Path(path)

    def exists(self) -> bool:
        return self.path.exists()

    def save(self, chunks: list[Chunk]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(c) for c in chunks]
        self.path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def load(self) -> list[Chunk]:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        return [Chunk(**item) for item in raw]
