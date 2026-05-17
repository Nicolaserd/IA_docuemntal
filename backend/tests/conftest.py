"""Fixtures comunes a todos los tests."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest


@pytest.fixture()
def tiny_data_dir(tmp_path: Path) -> Path:
    """Mini-dataset con la misma forma que data/ real."""
    data_dir = tmp_path / "data"
    (data_dir / "pages").mkdir(parents=True)
    (data_dir / "documents" / "complete").mkdir(parents=True)
    (data_dir / "documents" / "document").mkdir(parents=True)
    (data_dir / "documents" / "record").mkdir(parents=True)

    with (data_dir / "main_items.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "title", "version", "updated_at", "detail_url"])
        w.writerow([
            "PROCEDIMIENTOS", "EPIP02 - ESTIMACION DE INGRESOS Y GASTOS",
            "20", "2025-10-02", "https://example.org/epip02",
        ])
        w.writerow([
            "PROCEDIMIENTOS", "EPIP09 - RENDICION DE CUENTAS Y BALANCE SOCIAL",
            "14", "2024-12-04", "https://example.org/epip09",
        ])

    with (data_dir / "related_documents.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "parent_title", "macroprocess", "process", "code", "document_type",
            "name", "version", "approved_at", "document_url", "record_url",
        ])
        w.writerow([
            "EPIP02 - ESTIMACION DE INGRESOS Y GASTOS",
            "APOYO", "GESTION DOCUMENTAL", "ADOF001", "FORMATOS",
            "CARTA", "11", "2024-09-02", "https://example.org/adof001.pdf", "",
        ])
        w.writerow([
            "EPIP09 - RENDICION DE CUENTAS Y BALANCE SOCIAL",
            "ESTRATEGICO", "GESTION DE PLANEACION", "EPIG004", "GUIA",
            "GUIA DE SEGUIMIENTO", "4", "2025-02-25", "https://example.org/epig004.pdf", "",
        ])

    (data_dir / "planeacion.json").write_text(
        json.dumps(
            {
                "source": "https://example.org",
                "process_title": "GESTION DE PLANEACION INSTITUCIONAL",
                "structure_summary": {"PROCEDIMIENTO": "2", "FORMATOS": "1", "GUIA": "1"},
                "main_items": [],
            }
        ),
        encoding="utf-8",
    )

    (data_dir / "pages" / "01_EPIP02_test.html").write_text(
        "<html><body><h1>EPIP02</h1><p>Procedimiento para estimar ingresos, "
        "gastos y disposiciones generales de la Universidad de Cundinamarca. "
        "Versión 20 vigente desde 2025.</p></body></html>",
        encoding="utf-8",
    )
    (data_dir / "pages" / "04_EPIP09_test.html").write_text(
        "<html><body><h1>EPIP09</h1><p>Procedimiento de rendición de cuentas "
        "y balance social a la ciudadanía. Versión 14.</p></body></html>",
        encoding="utf-8",
    )
    return data_dir


@pytest.fixture()
def isolated_settings(tmp_path: Path, tiny_data_dir: Path, monkeypatch):
    """Settings + estado aislados para cada test."""
    monkeypatch.setenv("BACKEND_DATA_DIR", str(tiny_data_dir))
    monkeypatch.setenv("BACKEND_ARTIFACTS_DIR", str(tmp_path / "artifacts"))
    monkeypatch.setenv("BACKEND_CHUNK_SIZE", "60")
    monkeypatch.setenv("BACKEND_CHUNK_OVERLAP", "10")
    monkeypatch.setenv("BACKEND_MIN_CHUNK", "5")
    monkeypatch.setenv("BACKEND_VOCAB_SIZE", "500")
    monkeypatch.setenv("BACKEND_MAX_SEQ_LEN", "64")
    monkeypatch.setenv("BACKEND_EMB_DIM", "32")
    monkeypatch.setenv("BACKEND_LAYERS", "1")
    monkeypatch.setenv("BACKEND_HEADS", "2")
    monkeypatch.setenv("BACKEND_FF_DIM", "64")
    monkeypatch.setenv("BACKEND_PROJ_DIM", "32")
    monkeypatch.setenv("BACKEND_BATCH", "4")
    monkeypatch.setenv("BACKEND_EPOCHS", "2")
    monkeypatch.setenv("BACKEND_SEED", "123")
    import importlib

    from backend import config as cfg_mod
    importlib.reload(cfg_mod)
    from backend import state as state_mod
    importlib.reload(state_mod)
    state_mod.reset_state()
    yield cfg_mod.settings
    state_mod.reset_state()
