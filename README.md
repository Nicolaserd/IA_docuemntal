# IA_docuemntal

Sistema de Q&A con retrieval semántico sobre los documentos de **Gestión de
Planeación Institucional** de la Universidad de Cundinamarca. Encoder
Transformer propio en PyTorch entrenado con InfoNCE contrastivo + API FastAPI
+ frontend Next.js. Responde **únicamente** con base en los documentos
ingeridos en `data/`.

## Estructura

```
.
├── data/                 # CSV / JSON / HTML / PDF / DOCX / XLSX (no se modifica)
├── backend/              # FastAPI + PyTorch (capas: routers→services→repositories)
├── frontend/             # Next.js 14 + TS + Tailwind + pnpm
├── scrape_planeacion.py  # script que generó `data/` desde la plataforma UdeC
├── CLAUDE.md             # reglas y contexto del proyecto
└── README.md             # este archivo
```

## Stack

- **Backend**: Python 3.11, FastAPI, PyTorch (encoder Transformer hecho a mano),
  pdfplumber + python-docx + openpyxl para ingesta multi-formato.
- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind, pnpm.

## Cómo correrlo

Necesitas Python 3.11+ y Node 18+. Para detalles ampliados ver
[`backend/README.md`](backend/README.md) y [`frontend/README.md`](frontend/README.md).

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python -m backend.main ingest               # procesa data/  (~3 min)
python -m backend.main train --epochs 8     # entrena       (~15 min en CPU)
python -m backend.main serve                # API en :8000
```

### Frontend (otra terminal)

```powershell
cd frontend
pnpm install
pnpm dev                                    # http://localhost:3000
```

## Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest                                      # 25 tests
```

## Documentación

- [`CLAUDE.md`](CLAUDE.md) — reglas y contexto del proyecto (arquitectura,
  capas, anti-patrones).
- [`backend/README.md`](backend/README.md) — detalle del backend.
- [`frontend/README.md`](frontend/README.md) — detalle del frontend.
