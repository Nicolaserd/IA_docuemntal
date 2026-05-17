from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://plataforma.ucundinamarca.edu.co/aplicaciones/calidad/"
ENTRY_URL = urljoin(BASE_URL, "apl_gen_ini.jsp?id=2")
LOGIN_URL = urljoin(BASE_URL, "inicioSeguro_1.jsp")
MAIN_URL = urljoin(BASE_URL, "sad_car_pro.jsp")
OUT_DIR = Path("data")
PAGES_DIR = OUT_DIR / "pages"
DOCS_DIR = OUT_DIR / "documents"


@dataclass
class MainItem:
    section: str
    title: str
    version: str
    updated_at: str
    detail_url: str


@dataclass
class RelatedDocument:
    parent_title: str
    macroprocess: str
    process: str
    code: str
    document_type: str
    name: str
    version: str
    approved_at: str
    document_url: str | None
    record_url: str | None


def ensure_dirs() -> None:
    for path in (
        OUT_DIR,
        PAGES_DIR,
        DOCS_DIR,
        DOCS_DIR / "complete",
        DOCS_DIR / "document",
        DOCS_DIR / "record",
    ):
        path.mkdir(parents=True, exist_ok=True)


def start_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/136.0 Safari/537.36"
            )
        }
    )
    session.get(ENTRY_URL, timeout=30)
    session.post(
        LOGIN_URL,
        data={"pagina": "sad_car_pro.jsp", "ideocu_txt": "2"},
        timeout=30,
    )
    return session


def save_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def parse_main_page(html: str) -> tuple[str, dict[str, str], list[MainItem]]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.find("h2").get_text(" ", strip=True)

    summary_table = soup.select_one("table.tablanueva")
    headers = [th.get_text(" ", strip=True) for th in summary_table.select("thead tr")[1].find_all("th")]
    values = [td.get_text(" ", strip=True) for td in summary_table.select_one("tbody tr").find_all("td")]
    summary = dict(zip(headers, values))

    items: list[MainItem] = []
    current_section = None
    for row in soup.select("table.tablanueva.center tr"):
        ths = row.find_all("th")
        tds = row.find_all("td")
        if ths and len(ths) == 1:
            current_section = ths[0].get_text(" ", strip=True)
            continue
        if len(tds) == 3 and tds[0].find("a"):
            link = tds[0].find("a")
            items.append(
                MainItem(
                    section=current_section or "",
                    title=link.get_text(" ", strip=True),
                    version=tds[1].get_text(" ", strip=True),
                    updated_at=tds[2].get_text(" ", strip=True),
                    detail_url=urljoin(BASE_URL, link["href"]),
                )
            )
    return title, summary, items


def extract_complete_doc_url(soup: BeautifulSoup) -> str | None:
    for link in soup.find_all("a"):
        onclick = link.get("onclick", "")
        match = re.search(r"ventanaNueva\('([^']+)'\)", onclick)
        if match:
            candidate = match.group(1)
            if candidate.startswith("versiones/"):
                return urljoin(BASE_URL, candidate)
    return None


def extract_related_rows(parent_title: str, soup: BeautifulSoup) -> list[RelatedDocument]:
    rows: list[RelatedDocument] = []
    for tr in soup.select("table.tablanueva tbody tr"):
        cells = tr.find_all("td")
        if len(cells) < 9:
            continue

        text_cells = [cell.get_text(" ", strip=True) for cell in cells[:9]]
        document_url = None
        record_url = None

        for anchor in tr.find_all("a"):
            onclick = anchor.get("onclick", "")

            direct_match = re.search(r"ventanaNueva\('([^']+)'\)", onclick)
            if direct_match:
                candidate = direct_match.group(1)
                if candidate.startswith("download.jsp"):
                    document_url = urljoin(BASE_URL, candidate)

            relink_match = re.search(
                r"Verificacion_relink\('([^']+)','([^']+)','([^']+)','([^']+)'\)",
                onclick,
            )
            if relink_match:
                _id, doc_id, tipo, relink = relink_match.groups()
                record_url = urljoin(
                    BASE_URL,
                    f"download.jsp?file={relink}&id={doc_id}&tipo={tipo}",
                )

        rows.append(
            RelatedDocument(
                parent_title=parent_title,
                macroprocess=text_cells[0],
                process=text_cells[1],
                code=text_cells[2],
                document_type=text_cells[3],
                name=text_cells[4],
                version=text_cells[5],
                approved_at="-".join(text_cells[6:9]),
                document_url=document_url,
                record_url=record_url,
            )
        )
    return rows


def safe_filename(value: str) -> str:
    value = re.sub(r"[^\w.-]+", "_", value, flags=re.UNICODE)
    value = value.strip("_")
    return value[:180] or "file"


def download_file(session: requests.Session, url: str, target_dir: Path) -> str:
    response = session.get(url, timeout=60)
    response.raise_for_status()

    file_param = re.search(r"[?&]file=([^&]+)", url)
    if file_param:
        filename = file_param.group(1)
    else:
        filename = url.rstrip("/").split("/")[-1]

    target = target_dir / safe_filename(filename)
    target.write_bytes(response.content)
    return str(target.relative_to(OUT_DIR))


def main() -> None:
    ensure_dirs()
    session = start_session()

    main_html = session.get(MAIN_URL, timeout=30).text
    save_text(PAGES_DIR / "main_planeacion.html", main_html)
    title, summary, main_items = parse_main_page(main_html)

    related_docs: list[RelatedDocument] = []
    detail_pages: list[dict[str, str | None]] = []
    downloaded_files: list[dict[str, str]] = []

    for index, item in enumerate(main_items, start=1):
        html = session.get(item.detail_url, timeout=30).text
        page_name = f"{index:02d}_{safe_filename(item.title)}.html"
        save_text(PAGES_DIR / page_name, html)
        soup = BeautifulSoup(html, "html.parser")
        complete_doc_url = extract_complete_doc_url(soup)
        page_title = soup.find("h2").get_text(" ", strip=True)
        detail_pages.append(
            {
                "item_title": item.title,
                "page_title": page_title,
                "detail_url": item.detail_url,
                "complete_document_url": complete_doc_url,
                "saved_page": str((PAGES_DIR / page_name).relative_to(OUT_DIR)),
            }
        )
        related_docs.extend(extract_related_rows(item.title, soup))

        if complete_doc_url:
            saved_as = download_file(session, complete_doc_url, DOCS_DIR / "complete")
            downloaded_files.append(
                {
                    "kind": "complete_document",
                    "source_url": complete_doc_url,
                    "saved_as": saved_as,
                }
            )

    seen_urls: set[str] = set()
    for row in related_docs:
        for kind, url in (("document", row.document_url), ("record", row.record_url)):
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            saved_as = download_file(session, url, DOCS_DIR / kind)
            downloaded_files.append({"kind": kind, "source_url": url, "saved_as": saved_as})

    payload = {
        "source": ENTRY_URL,
        "process_title": title,
        "structure_summary": summary,
        "main_items": [asdict(item) for item in main_items],
        "detail_pages": detail_pages,
        "related_documents": [asdict(doc) for doc in related_docs],
        "downloaded_files": downloaded_files,
    }
    (OUT_DIR / "planeacion.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with (OUT_DIR / "main_items.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(asdict(main_items[0]).keys()))
        writer.writeheader()
        writer.writerows(asdict(item) for item in main_items)

    with (OUT_DIR / "related_documents.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(asdict(related_docs[0]).keys()))
        writer.writeheader()
        writer.writerows(asdict(doc) for doc in related_docs)

    with (OUT_DIR / "README.md").open("w", encoding="utf-8-sig") as fh:
        fh.write(
            "\n".join(
                [
                    f"# {title}",
                    "",
                    f"- Fuente: {ENTRY_URL}",
                    f"- Ítems principales extraídos: {len(main_items)}",
                    f"- Documentos relacionados extraídos: {len(related_docs)}",
                    f"- Archivos descargados: {len(downloaded_files)}",
                    "",
                    "## Archivos generados",
                    "",
                    "- `planeacion.json`: consolidado completo en formato estructurado.",
                    "- `main_items.csv`: procedimientos/programas principales.",
                    "- `related_documents.csv`: documentos vinculados a cada procedimiento/programa.",
                    "- `pages/`: copias HTML de la página principal y de cada detalle.",
                    "- `documents/complete/`: documentos completos de cada procedimiento/programa.",
                    "- `documents/document/`: documentos descargables vinculados.",
                    "- `documents/record/`: registros editables vinculados.",
                ]
            )
        )


if __name__ == "__main__":
    main()
