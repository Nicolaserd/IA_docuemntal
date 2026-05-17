# Backend de Retrieval Semántico — Planeación Institucional UdeC

Red neuronal **encoder Transformer** implementada en PyTorch (arquitectura propia
hecha a mano: MHA + FFN + LayerNorm), entrenada con **InfoNCE contrastivo**
sobre los documentos de `data/` para responder únicamente preguntas relacionadas
con la **Gestión de Planeación Institucional** de la Universidad de Cundinamarca.

No es un generador de texto: dado una pregunta, devuelve los **fragmentos
literales** (top-k) más relevantes con su metadata (procedimiento, código,
versión, URL, archivo fuente). Si la similitud está por debajo de un umbral,
marca la pregunta como **fuera de dominio**.

---

## Arquitectura

```
data/  (CSV + JSON + HTML + PDF + DOCX + XLSX)
  │
  ▼
ingestion.py  →  RawDocument(text, procedure_code, version, url, ...)
  │
  ▼
chunking.py   →  Chunk (sliding window por palabras con overlap)
  │
  ▼                          ┌──────────────┐
tokenizer.py  (word-level    │ artifacts/   │
              normalizado    │  chunks.json │
              para español)  │  tokenizer.  │
  │                          │  model.pt    │
  ▼                          │  index.pt    │
model.py      (Embedding +   └──────────────┘
              N × [MHA + FFN + LN] +
              mean-pool + projection + L2)
  │
  ▼
training.py   (InfoNCE simétrico, AdamW, in-batch negatives,
               pares positivos: mismo procedimiento + self-augmented)
  │
  ▼
index.py      (matriz de embeddings + cosine search)
  │
  ▼
inference.py  →  api.py  (FastAPI)
```

---

## Instalación

Desde `backend/`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> CPU es suficiente para este volumen de datos. Si tienes GPU CUDA, PyTorch la
> usará automáticamente.

---

## Uso

### 1) Levantar el API

```powershell
python -m backend.main serve --host 127.0.0.1 --port 8000
```

Documentación interactiva: <http://127.0.0.1:8000/docs>

### 2) Ingerir los datos (procesa `data/`)

```powershell
curl.exe -X POST http://127.0.0.1:8000/ingest
```

Lee CSV/JSON/HTML/PDF/DOCX/XLSX, los normaliza, divide en chunks con metadata
y los persiste en `artifacts/chunks.json`.

### 3) Entrenar el encoder

```powershell
curl.exe -X POST http://127.0.0.1:8000/train -H "Content-Type: application/json" -d "{\"epochs\": 8}"
```

Construye vocabulario, instancia el `TextEncoder`, entrena con InfoNCE,
guarda `model.pt`, `tokenizer.json` e `index.pt`. ~30–90 s en CPU.

### 4) Preguntar

```powershell
curl.exe -X POST http://127.0.0.1:8000/ask -H "Content-Type: application/json" -d "{\"question\": \"¿cómo se hace la rendición de cuentas?\", \"top_k\": 3}"
```

Respuesta (forma):

```json
{
  "question": "...",
  "in_domain": true,
  "note": null,
  "hits": [
    {
      "score": 0.78,
      "procedure_code": "EPIP09",
      "procedure_title": "EPIP09 - RENDICION DE CUENTAS Y BALANCE SOCIAL",
      "document_code": null,
      "document_name": null,
      "version": "14",
      "source_file": "pages/04_EPIP09_-_...html",
      "chunk_index": 0,
      "text": "Procedimiento de rendición de cuentas...",
      "url": "https://plataforma.ucundinamarca.edu.co/..."
    },
    ...
  ]
}
```

### CLI alternativo (sin servidor)

```powershell
python -m backend.main ingest
python -m backend.main train --epochs 8
python -m backend.main ask "estimacion de ingresos y gastos" --top-k 5
```

---

## Tests

```powershell
pytest
```

Cubre tokenizer, ingesta, chunking, forward del encoder (formas, L2-norm,
padding invariance, gradientes), pérdida InfoNCE, pipeline end-to-end
(ingest → train → ask) y el API FastAPI con `TestClient`.

---

## Configuración por variables de entorno

Todos los hiperparámetros viven en [backend/config.py](backend/config.py) y se
pueden sobreescribir sin tocar código:

| Variable | Default | Descripción |
|----------|---------|-------------|
| `BACKEND_DATA_DIR` | `../data` | Carpeta con CSV/JSON/HTML/docs |
| `BACKEND_ARTIFACTS_DIR` | `./artifacts` | Dónde guardar modelo/índice |
| `BACKEND_CHUNK_SIZE` | `180` | Palabras por chunk |
| `BACKEND_CHUNK_OVERLAP` | `40` | Overlap entre chunks |
| `BACKEND_VOCAB_SIZE` | `12000` | Tamaño máximo de vocab |
| `BACKEND_MAX_SEQ_LEN` | `192` | Tokens por secuencia |
| `BACKEND_EMB_DIM` | `128` | Dim. de embeddings |
| `BACKEND_LAYERS` | `2` | Capas del encoder |
| `BACKEND_HEADS` | `4` | Heads de atención |
| `BACKEND_FF_DIM` | `256` | Dim. del feed-forward |
| `BACKEND_PROJ_DIM` | `128` | Dim. de salida |
| `BACKEND_BATCH` | `32` | Batch size |
| `BACKEND_EPOCHS` | `8` | Epochs de entrenamiento |
| `BACKEND_LR` | `3e-4` | Learning rate |
| `BACKEND_TAU` | `0.07` | Temperatura InfoNCE |
| `BACKEND_MIN_SCORE` | `0.15` | Umbral para considerar "in-domain" |

---

## Limitaciones reconocidas

- El corpus es pequeño (~75 documentos). El modelo aprende a discriminar entre
  procedimientos pero no a "razonar". Para preguntas muy específicas que no
  aparezcan literalmente, el retrieval puede fallar.
- El tokenizador es word-level con normalización básica (sin tildes,
  lowercase). No usa subword (BPE/WordPiece). Palabras raras no vistas en el
  corpus quedan como `[UNK]`.
- Las preguntas claramente fuera del dominio devuelven `in_domain: false`
  según un umbral configurable, no por una clasificación binaria entrenada.
