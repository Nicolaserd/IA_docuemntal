"""Tokenizador propio word-level con normalización para español.

- Lowercase + eliminación de tildes (NFKD).
- Separa puntuación como tokens propios para conservar señal sintáctica.
- Construye vocabulario a partir del corpus; capa en `vocab_size`.
- Tokens especiales: [PAD]=0, [UNK]=1, [CLS]=2.

Notar: este módulo NO sabe persistir a disco. La persistencia vive en
`repositories/tokenizer_repository.py`.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Iterable

PAD_TOKEN = "[PAD]"
UNK_TOKEN = "[UNK]"
CLS_TOKEN = "[CLS]"
SPECIAL_TOKENS = (PAD_TOKEN, UNK_TOKEN, CLS_TOKEN)

_WORD_RE = re.compile(r"[a-z0-9ñ]+|[^\sa-z0-9ñ]", re.IGNORECASE)


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalize(text: str) -> str:
    if not text:
        return ""
    return _strip_accents(text).lower()


def basic_tokenize(text: str) -> list[str]:
    return _WORD_RE.findall(normalize(text))


class WordTokenizer:
    def __init__(self, vocab_size: int = 12000):
        self.vocab_size = vocab_size
        self.token_to_id: dict[str, int] = {}
        self.id_to_token: list[str] = []
        for tok in SPECIAL_TOKENS:
            self._add_token(tok)

    @property
    def pad_id(self) -> int:
        return self.token_to_id[PAD_TOKEN]

    @property
    def unk_id(self) -> int:
        return self.token_to_id[UNK_TOKEN]

    @property
    def cls_id(self) -> int:
        return self.token_to_id[CLS_TOKEN]

    def __len__(self) -> int:
        return len(self.id_to_token)

    def fit(self, texts: Iterable[str]) -> "WordTokenizer":
        counter: Counter[str] = Counter()
        for t in texts:
            counter.update(basic_tokenize(t))
        budget = max(0, self.vocab_size - len(SPECIAL_TOKENS))
        for tok, _ in counter.most_common(budget):
            if tok not in self.token_to_id:
                self._add_token(tok)
        return self

    def encode(self, text: str, max_len: int, add_cls: bool = True) -> list[int]:
        ids: list[int] = []
        if add_cls:
            ids.append(self.cls_id)
        for tok in basic_tokenize(text):
            ids.append(self.token_to_id.get(tok, self.unk_id))
            if len(ids) >= max_len:
                break
        ids = ids[:max_len]
        if len(ids) < max_len:
            ids.extend([self.pad_id] * (max_len - len(ids)))
        return ids

    def encode_batch(self, texts: list[str], max_len: int) -> list[list[int]]:
        return [self.encode(t, max_len) for t in texts]

    def decode(self, ids: list[int], skip_special: bool = True) -> str:
        out: list[str] = []
        for i in ids:
            if i < 0 or i >= len(self.id_to_token):
                continue
            tok = self.id_to_token[i]
            if skip_special and tok in SPECIAL_TOKENS:
                continue
            out.append(tok)
        return " ".join(out)

    def to_state(self) -> dict:
        return {"vocab_size": self.vocab_size, "id_to_token": list(self.id_to_token)}

    @classmethod
    def from_state(cls, state: dict) -> "WordTokenizer":
        tok = cls(vocab_size=state["vocab_size"])
        tok.token_to_id = {}
        tok.id_to_token = []
        for t in state["id_to_token"]:
            tok._add_token(t)
        return tok

    def _add_token(self, tok: str) -> int:
        if tok in self.token_to_id:
            return self.token_to_id[tok]
        idx = len(self.id_to_token)
        self.id_to_token.append(tok)
        self.token_to_id[tok] = idx
        return idx
