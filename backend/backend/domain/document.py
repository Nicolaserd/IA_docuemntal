"""Documento crudo recién extraído de una fuente (CSV/JSON/HTML/PDF/DOCX/XLSX)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional


@dataclass
class RawDocument:
    source_file: str
    kind: str  # csv_row | json | html | pdf | docx | xlsx
    text: str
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
