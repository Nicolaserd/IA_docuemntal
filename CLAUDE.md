# CLAUDE.md — UdeC Planeación QA

Contexto y reglas para Claude Code al trabajar en este proyecto. Mantener
breve y orientado a decisiones — el código habla por sí solo.

---

## Qué es este proyecto

Sistema de Q&A por **retrieval semántico** sobre los documentos del proceso
**Gestión de Planeación Institucional** de la Universidad de Cundinamarca
(EPIP02–EPIP22, EPI-PG01: procedimientos, programas, formatos, guías,
manuales, instructivos). La data vive en `data/` y NO se debe modificar.

Dos partes:

- **`backend/`** — FastAPI + PyTorch. Encoder Transformer propio (MHA + FFN
  + LN hechos a mano) entrenado con InfoNCE contrastivo. Expone `/chat`,
  `/admin/ingest`, `/admin/train`, `/admin/stats`, `/health`.
- **`frontend/`** — Next.js 14 (App Router) + TypeScript + Tailwind + pnpm.
  Chat tipo ChatGPT (una conversación en memoria) que muestra fuentes con
  metadata de cada respuesta.

NO es un generador de texto. Devuelve los **fragmentos literales** más
relevantes con un mensaje del asistente que los resume. Si el score top
está bajo el umbral (`BACKEND_MIN_SCORE`), marca la pregunta como fuera de
dominio.

---

## Reglas de oro

1. **Solo se responde con base en `data/`**. Nunca usar conocimiento externo
   en respuestas generadas. Si la data no contiene la respuesta, decirlo.
2. **No mockear**. Tests del backend usan un mini-dataset real (ver
   `tests/conftest.py::tiny_data_dir`). Tests del frontend deben golpear el
   `apiClient` real con `msw` o servidor de prueba, no stubs in-component.
3. **No modificar `data/`**. Es la fuente única. Si necesitas datos
   sintéticos, crea fixtures en `tests/`.
4. **Idioma**: el código, comentarios, docs y mensajes de usuario en
   **español**. Los nombres de variables/clases en **inglés** (estilo
   estándar Python/TS).
5. **Pregunta antes de asumir** cuando una decisión tenga consecuencias
   arquitectónicas (nuevo endpoint, cambio de modelo, persistencia,
   librería pesada).
6. **No introducir nuevas dependencias sin razón explícita**. Especialmente
   en frontend: no agregar shadcn, zustand, react-query, axios, etc. sin
   discutirlo. Hoy el stack es: Next + React + Tailwind + fetch nativo.

---

## Arquitectura — backend (capas)

```
backend/backend/
  api.py            # FastAPI app factory: monta routers + CORS
  config.py         # Settings dataclass (todo viene de env vars)
  dependencies.py   # FastAPI Depends factories
  state.py          # AppState singleton: tokenizer + modelo + chunks + retrieval
  main.py           # CLI: ingest / train / serve / chat

  domain/           # entidades puras (NO importan PyTorch ni I/O)
    document.py     # RawDocument
    chunk.py        # Chunk
    conversation.py # Message, Conversation

  ml/               # red neuronal (NO sabe persistir)
    encoder.py      # TextEncoder, EncoderConfig (MHA+FFN+LN propios)
    tokenizer.py    # WordTokenizer (word-level normalizado para ES)
    dataset.py      # ContrastivePairsDataset
    losses.py       # info_nce_loss

  repositories/     # I/O — únicos que tocan disco
    data_source_repository.py  # CSV/JSON/HTML/PDF/DOCX/XLSX
    chunk_repository.py        # chunks.json
    tokenizer_repository.py    # tokenizer.json
    model_repository.py        # model.pt
    index_repository.py        # index.pt

  services/         # lógica de negocio (NO conocen HTTP)
    chunking_service.py
    ingestion_service.py
    training_service.py
    retrieval_service.py
    chat_service.py   # orquestador con historial de mensajes

  routers/          # HTTP — solo wiring entre schemas y services
    health.py
    admin.py        # /admin/ingest, /admin/train, /admin/stats
    chat.py         # /chat

  schemas/          # Pydantic
    admin.py
    chat.py
```

### Reglas de dependencias

- `domain/` no importa de ninguna otra capa.
- `ml/` puede importar de `domain/`.
- `repositories/` puede importar de `domain/` y `ml/`.
- `services/` puede importar de `domain/`, `ml/`, `repositories/`.
- `routers/` solo importan de `services/`, `schemas/`, `dependencies.py`.
- **Ningún router contiene lógica de negocio**. Si un handler crece, mueve a
  un service.
- **Ningún service hace `open()`/`torch.save()` directo**. Va a repositories.

### Persistencia

Los artefactos viven en `backend/artifacts/`:
- `chunks.json` — texto fragmentado + metadata
- `tokenizer.json` — vocabulario aprendido
- `model.pt` — state_dict + config del encoder
- `index.pt` — embeddings de todos los chunks + chunk_ids

`AppState.bootstrap()` los carga al arrancar el proceso. Si falta alguno,
el chat devuelve `400 No hay datos / no está entrenado`.

---

## Arquitectura — frontend (servicios + hooks + componentes)

```
frontend/
  app/                   # App Router (Next 14)
    layout.tsx
    page.tsx             # monta <ChatWindow/>
    globals.css

  components/
    chat/                # piezas del dominio chat
      ChatWindow.tsx     # contenedor
      ChatHeader.tsx     # health + stats del backend
      MessageList.tsx
      MessageBubble.tsx
      SourceCard.tsx     # render de 1 hit
      Composer.tsx       # input + Enter
    ui/                  # primitives genéricos sin deps externas
      Button.tsx
      TextArea.tsx

  lib/
    services/            # ÚNICA capa que llama fetch
      apiClient.ts       # baseURL + timeout + ApiError
      chatService.ts     # POST /chat
      adminService.ts    # GET /admin/stats /health
    hooks/
      useChat.ts         # estado de la conversación + cancelación
    types/
      chat.ts            # espejo TS de los Pydantic
```

### Reglas

- **Los componentes no llaman `fetch`**. Usan los hooks (`useChat`); los
  hooks delegan en `lib/services/*`.
- **`apiClient` es la única fuente de URL del backend**. La env var
  `NEXT_PUBLIC_API_BASE_URL` es el único punto de configuración.
- **Cancelación**: si el usuario manda otra pregunta antes de que llegue la
  respuesta anterior, `useChat` aborta el request en vuelo. Ver
  `useChat.ts` (uso de `AbortController` + `inFlightCtrl`).
- **Tipos sincronizados**: si cambias un schema Pydantic en
  `backend/schemas/chat.py`, actualiza `frontend/lib/types/chat.ts` en el
  mismo commit.

---

## Tests

### Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q   # 25 tests, ~6s
```

Cubre: tokenizer, ingesta multi-formato, chunking, encoder (formas,
L2-norm, padding invariance, gradientes), pérdida InfoNCE, pipeline E2E
(ingest → train → chat), chat con historial, API FastAPI con TestClient.

### Frontend

No hay tests aún. Si los agregas, usa Vitest + Testing Library. Los tests
de servicios mockean `fetch` con `msw`, no parchean `apiClient` interno.

---

## Comandos frecuentes

### Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1

python -m backend.main ingest                 # procesa data/
python -m backend.main train --epochs 8       # entrena
python -m backend.main serve                  # API en :8000
python -m backend.main chat "tu pregunta"     # CLI chat

pytest -q                                     # tests
```

### Frontend

```powershell
cd frontend
pnpm install
pnpm dev          # :3000
pnpm typecheck
pnpm build
```

### Levantar todo (dos terminales)

```powershell
# Terminal A:
cd backend; .\.venv\Scripts\Activate.ps1; python -m backend.main serve

# Terminal B:
cd frontend; pnpm dev
```

---

## Configuración

Todos los hiperparámetros del backend viven en `backend/backend/config.py`
y se sobreescriben con env vars prefijadas `BACKEND_*`. No agregar
configuración hardcodeada en services — pasarla por el constructor (ya está
así en `state.py`).

| Categoría | Variables clave |
|-----------|-----------------|
| Rutas | `BACKEND_DATA_DIR`, `BACKEND_ARTIFACTS_DIR` |
| CORS | `BACKEND_CORS_ORIGINS` (csv) |
| Chunking | `BACKEND_CHUNK_SIZE`, `BACKEND_CHUNK_OVERLAP`, `BACKEND_MIN_CHUNK` |
| Tokenizer | `BACKEND_VOCAB_SIZE`, `BACKEND_MAX_SEQ_LEN` |
| Modelo | `BACKEND_EMB_DIM`, `BACKEND_LAYERS`, `BACKEND_HEADS`, `BACKEND_FF_DIM`, `BACKEND_DROPOUT`, `BACKEND_PROJ_DIM` |
| Entrenamiento | `BACKEND_BATCH`, `BACKEND_EPOCHS`, `BACKEND_LR`, `BACKEND_WD`, `BACKEND_TAU`, `BACKEND_SEED` |
| Retrieval | `BACKEND_TOP_K`, `BACKEND_MIN_SCORE` |

Frontend: solo `NEXT_PUBLIC_API_BASE_URL`.

---

## Anti-patrones a evitar

- ❌ Llamar `fetch` en un componente. Va al hook → service.
- ❌ `open("artifacts/...")` dentro de un service. Va a un repository.
- ❌ Lógica de negocio dentro de un router. Va a un service.
- ❌ Importar PyTorch dentro de `domain/`. Mantener domain puro.
- ❌ Importar de `frontend/` en `backend/` (¡son procesos separados!).
- ❌ Hardcodear URLs/puertos. Todo por env var.
- ❌ Comentarios redundantes (`# incrementa contador`). Solo el "por qué".
- ❌ Wrappers ceremoniosos para una sola llamada.
- ❌ Generar respuestas de texto que no estén basadas en hits del retrieval.

---

## Cuando agregues una nueva fuente de datos

1. Si es un formato nuevo (e.g. `.pptx`), añade un parser en
   `repositories/data_source_repository.py` siguiendo el patrón de los
   existentes (try-import opcional, log y skip si falla).
2. Añade un fixture en `tests/conftest.py::tiny_data_dir` que genere un
   archivo mínimo de ese formato.
3. Añade un test en `tests/test_ingestion.py`.
4. Actualiza `data/README.md` si el formato es relevante de documentar.

## Cuando agregues un nuevo endpoint

1. Schema Pydantic en `schemas/<area>.py`.
2. Si necesita lógica nueva: nuevo método en el service correspondiente (o
   un service nuevo si es otro dominio).
3. Handler delgado en `routers/<area>.py`, usando `Depends`.
4. Si el frontend lo consume: función en `lib/services/<area>Service.ts` y
   tipos en `lib/types/`.
5. Test en `tests/test_api.py`.
