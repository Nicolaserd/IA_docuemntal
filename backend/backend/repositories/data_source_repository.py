"""Lee la carpeta `data/` y devuelve RawDocument crudos.

Soporta: CSV, JSON, HTML, PDF, DOCX, XLSX. Cada formato tiene su parser
privado; si una librería opcional no está disponible, se loggea y se omite
(el sistema sigue funcionando con menos fuentes).
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from ..domain.document import RawDocument

logger = logging.getLogger(__name__)

_PROCEDURE_RE = re.compile(r"\b(EPI[A-Z]*\d+|EPI-[A-Z]+\d+)\b")
_WHITESPACE_RE = re.compile(r"\s+")


def _clean(text: str) -> str:
    if not text:
        return ""
    return _WHITESPACE_RE.sub(" ", text).strip()


def _extract_procedure_code(text: str | None) -> str | None:
    if not text:
        return None
    m = _PROCEDURE_RE.search(text)
    return m.group(1) if m else None


class DataSourceRepository:
    """Adapter al filesystem de `data/`."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    # ------------------------------------------------------------ API
    def load_all(self) -> list[RawDocument]:
        if not self.data_dir.is_dir():
            raise FileNotFoundError(f"data_dir no existe: {self.data_dir}")
        docs: list[RawDocument] = []
        docs.extend(self._load_planeacion_json())
        docs.extend(self._load_main_csv())
        docs.extend(self._load_related_csv())
        docs.extend(self._load_html_pages())
        docs.extend(self._load_binary_documents())
        logger.info("Ingestados %d documentos crudos desde %s", len(docs), self.data_dir)
        return docs

    # ------------------------------------------------------------ CSV/JSON
    def _load_main_csv(self) -> list[RawDocument]:
        path = self.data_dir / "main_items.csv"
        if not path.exists():
            return []
        df = pd.read_csv(path)
        out: list[RawDocument] = []
        for _, row in df.iterrows():
            title = str(row.get("title", ""))
            section = str(row.get("section", ""))
            text = (
                f"{section}. {title}. "
                f"Versión {row.get('version', '')}. "
                f"Actualizado {row.get('updated_at', '')}."
            )
            out.append(
                RawDocument(
                    source_file="main_items.csv",
                    kind="csv_row",
                    text=_clean(text),
                    procedure_code=_extract_procedure_code(title),
                    procedure_title=title,
                    version=str(row.get("version", "")) or None,
                    url=str(row.get("detail_url", "")) or None,
                    extra={"section": section, "updated_at": str(row.get("updated_at", ""))},
                )
            )
        return out

    def _load_related_csv(self) -> list[RawDocument]:
        path = self.data_dir / "related_documents.csv"
        if not path.exists():
            return []
        df = pd.read_csv(path)
        out: list[RawDocument] = []
        for _, row in df.iterrows():
            parent_title = str(row.get("parent_title", ""))
            name = str(row.get("name", ""))
            code = str(row.get("code", ""))
            doc_type = str(row.get("document_type", ""))
            text = (
                f"{doc_type} {code} - {name}. "
                f"Pertenece al procedimiento {parent_title}. "
                f"Macroproceso {row.get('macroprocess', '')}, "
                f"proceso {row.get('process', '')}. "
                f"Versión {row.get('version', '')}, aprobado {row.get('approved_at', '')}."
            )
            out.append(
                RawDocument(
                    source_file="related_documents.csv",
                    kind="csv_row",
                    text=_clean(text),
                    procedure_code=_extract_procedure_code(parent_title),
                    procedure_title=parent_title,
                    document_code=code or None,
                    document_name=name or None,
                    document_type=doc_type or None,
                    version=str(row.get("version", "")) or None,
                    url=str(row.get("document_url", "")) or None,
                    extra={
                        "macroprocess": str(row.get("macroprocess", "")),
                        "process": str(row.get("process", "")),
                        "approved_at": str(row.get("approved_at", "")),
                        "record_url": str(row.get("record_url", "")),
                    },
                )
            )
        return out

    def _load_planeacion_json(self) -> list[RawDocument]:
        path = self.data_dir / "planeacion.json"
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            logger.warning("planeacion.json ilegible: %s", e)
            return []
        process_title = data.get("process_title", "")
        structure = data.get("structure_summary", {})
        overview = f"Proceso institucional: {process_title}. "
        if structure:
            overview += "Estructura documental — " + ", ".join(f"{k}: {v}" for k, v in structure.items()) + "."
        return [
            RawDocument(
                source_file="planeacion.json",
                kind="json",
                text=_clean(overview),
                procedure_title=process_title,
                url=data.get("source"),
                extra={"section": "overview"},
            )
        ]

    # ------------------------------------------------------------ HTML
    def _load_html_pages(self) -> list[RawDocument]:
        pages_dir = self.data_dir / "pages"
        if not pages_dir.is_dir():
            return []
        out: list[RawDocument] = []
        for path in sorted(pages_dir.glob("*.html")):
            text = self._parse_html(path)
            if not text:
                continue
            code = _extract_procedure_code(path.stem.replace("_", " ")) or _extract_procedure_code(text)
            out.append(
                RawDocument(
                    source_file=str(path.relative_to(self.data_dir)).replace("\\", "/"),
                    kind="html",
                    text=text,
                    procedure_code=code,
                    procedure_title=path.stem.replace("_", " "),
                )
            )
        return out

    # ------------------------------------------------------------ binarios
    def _load_binary_documents(self) -> list[RawDocument]:
        docs_root = self.data_dir / "documents"
        if not docs_root.is_dir():
            return []
        out: list[RawDocument] = []
        for path in sorted(docs_root.rglob("*")):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix == ".pdf":
                text, kind = self._parse_pdf(path), "pdf"
            elif suffix == ".docx":
                text, kind = self._parse_docx(path), "docx"
            elif suffix == ".xlsx":
                text, kind = self._parse_xlsx(path), "xlsx"
            else:
                continue
            if not text:
                continue
            out.append(
                RawDocument(
                    source_file=str(path.relative_to(self.data_dir)).replace("\\", "/"),
                    kind=kind,
                    text=text,
                    procedure_code=_extract_procedure_code(text),
                    extra={"folder": path.parent.name},
                )
            )
        return out

    # ------------------------------------------------------------ parsers
    @staticmethod
    def _parse_html(path: Path) -> str:
        try:
            html = path.read_text(encoding="utf-8", errors="ignore")
        except OSError as e:
            logger.warning("No se pudo leer HTML %s: %s", path, e)
            return ""
        soup = BeautifulSoup(html, "lxml")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return _clean(soup.get_text(separator=" "))

    @staticmethod
    def _parse_pdf(path: Path) -> str:
        try:
            import pdfplumber
        except ImportError:
            logger.warning("pdfplumber no disponible; se omite %s", path)
            return ""
        pieces: list[str] = []
        try:
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    try:
                        txt = page.extract_text() or ""
                    except Exception as e:  # noqa: BLE001
                        logger.debug("Página rota en %s: %s", path, e)
                        txt = ""
                    if txt:
                        pieces.append(txt)
        except Exception as e:  # noqa: BLE001
            logger.warning("PDF ilegible %s: %s", path, e)
            return ""
        return _clean(" ".join(pieces))

    @staticmethod
    def _parse_docx(path: Path) -> str:
        try:
            from docx import Document as DocxDocument
        except ImportError:
            logger.warning("python-docx no disponible; se omite %s", path)
            return ""
        try:
            doc = DocxDocument(str(path))
        except Exception as e:  # noqa: BLE001
            logger.warning("DOCX ilegible %s: %s", path, e)
            return ""
        pieces = [p.text for p in doc.paragraphs if p.text]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text:
                        pieces.append(cell.text)
        return _clean(" ".join(pieces))

    @staticmethod
    def _parse_xlsx(path: Path) -> str:
        try:
            from openpyxl import load_workbook
        except ImportError:
            logger.warning("openpyxl no disponible; se omite %s", path)
            return ""
        try:
            wb = load_workbook(str(path), data_only=True, read_only=True)
        except Exception as e:  # noqa: BLE001
            logger.warning("XLSX ilegible %s: %s", path, e)
            return ""
        pieces: list[str] = []
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                for value in row:
                    if value is None:
                        continue
                    pieces.append(str(value))
        return _clean(" ".join(pieces))
