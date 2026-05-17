"""Dataset contrastivo para entrenar el encoder.

Cada muestra es un par (anchor, positive). Negativos: in-batch.

Pares positivos:
1. Chunks del mismo `procedure_code`.
2. Self-augmented con word-dropout (estilo SimCSE) para tener señal incluso
   cuando un procedimiento tiene un solo chunk.
"""
from __future__ import annotations

import random
from collections import defaultdict

import torch
from torch.utils.data import Dataset

from ..domain.chunk import Chunk
from .tokenizer import WordTokenizer, basic_tokenize


def _augment(text: str, rng: random.Random, drop_prob: float = 0.15) -> str:
    tokens = basic_tokenize(text)
    if not tokens:
        return text
    kept = [t for t in tokens if rng.random() > drop_prob]
    if not kept:
        kept = [rng.choice(tokens)]
    return " ".join(kept)


class ContrastivePairsDataset(Dataset):
    def __init__(
        self,
        chunks: list[Chunk],
        tokenizer: WordTokenizer,
        max_seq_len: int,
        seed: int = 42,
        max_pairs_per_group: int = 8,
    ):
        if not chunks:
            raise ValueError("ContrastivePairsDataset requiere al menos un chunk")
        self.chunks = chunks
        self.tokenizer = tokenizer
        self.max_seq_len = max_seq_len
        self.rng = random.Random(seed)
        self.max_pairs_per_group = max_pairs_per_group
        self.pairs: list[tuple[int, int, bool]] = []
        self._build_pairs()

    def _build_pairs(self) -> None:
        by_group: dict[str, list[int]] = defaultdict(list)
        for idx, ch in enumerate(self.chunks):
            key = ch.procedure_code or f"__solo_{ch.source_file}"
            by_group[key].append(idx)

        pairs: list[tuple[int, int, bool]] = []
        for group_indices in by_group.values():
            if len(group_indices) >= 2:
                shuffled = list(group_indices)
                self.rng.shuffle(shuffled)
                used = 0
                for i in range(len(shuffled)):
                    for j in range(i + 1, len(shuffled)):
                        pairs.append((shuffled[i], shuffled[j], False))
                        used += 1
                        if used >= self.max_pairs_per_group:
                            break
                    if used >= self.max_pairs_per_group:
                        break
            for idx in group_indices:
                pairs.append((idx, idx, True))

        self.rng.shuffle(pairs)
        self.pairs = pairs

    def resample(self) -> None:
        self.rng.shuffle(self.pairs)

    def __len__(self) -> int:
        return len(self.pairs)

    def __getitem__(self, item: int) -> tuple[torch.Tensor, torch.Tensor]:
        i, j, augmented = self.pairs[item]
        anchor_text = self.chunks[i].text
        positive_text = self.chunks[j].text
        if augmented:
            anchor_text = _augment(anchor_text, self.rng)
            positive_text = _augment(positive_text, self.rng)
        a = self.tokenizer.encode(anchor_text, self.max_seq_len)
        p = self.tokenizer.encode(positive_text, self.max_seq_len)
        return torch.tensor(a, dtype=torch.long), torch.tensor(p, dtype=torch.long)


def collate(batch: list[tuple[torch.Tensor, torch.Tensor]]) -> tuple[torch.Tensor, torch.Tensor]:
    anchors = torch.stack([b[0] for b in batch], dim=0)
    positives = torch.stack([b[1] for b in batch], dim=0)
    return anchors, positives
