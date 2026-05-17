"""Chunk indexable: fragmento de texto + metadata heredada del documento padre."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional


@dataclass
class Chunk:
    chunk_id: str
    text: str
    chunk_index: int
    source_file: str
    kind: str
    procedure_code: Optional[str] = None
    procedure_title: Optional[str] = None
    document_code: Optional[str] = None
    document_name: Optional[str] = None
    document_type: Optional[str] = None
    version: Optional[str] = None
    url: Optional[str] = None
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)
