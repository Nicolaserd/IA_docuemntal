"""Persistencia del tokenizador en JSON."""
from __future__ import annotations

import json
from pathlib import Path

from ..ml.tokenizer import WordTokenizer


class TokenizerRepository:
    def __init__(self, path: Path):
        self.path = Path(path)

    def exists(self) -> bool:
        return self.path.exists()

    def save(self, tokenizer: WordTokenizer) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(tokenizer.to_state(), ensure_ascii=False),
            encoding="utf-8",
        )

    def load(self) -> WordTokenizer:
        state = json.loads(self.path.read_text(encoding="utf-8"))
        return WordTokenizer.from_state(state)
