# Frontend — UdeC Planeación QA

Next.js 14 (App Router) + TypeScript + Tailwind CSS. Chat con la IA del
backend. Una sola conversación en memoria (se pierde al recargar).

## Estructura

```
frontend/
├── app/
│   ├── layout.tsx            # root layout
│   ├── page.tsx              # monta <ChatWindow />
│   └── globals.css           # tailwind base
├── components/
│   ├── chat/                 # piezas del chat
│   │   ├── ChatWindow.tsx    # contenedor + composición
│   │   ├── ChatHeader.tsx    # health + stats del backend
│   │   ├── MessageList.tsx   # scroll de mensajes
│   │   ├── MessageBubble.tsx # burbuja usuario/IA + fuentes
│   │   ├── SourceCard.tsx    # 1 chunk-fuente
│   │   └── Composer.tsx      # input + Enter para enviar
│   └── ui/                   # primitives propios
│       ├── Button.tsx
│       └── TextArea.tsx
└── lib/
    ├── services/             # capa de servicios (todo I/O al backend)
    │   ├── apiClient.ts      # fetch + timeout + ApiError
    │   ├── chatService.ts    # POST /chat
    │   └── adminService.ts   # GET /admin/stats, /health
    ├── hooks/
    │   └── useChat.ts        # estado del chat + cancelación de requests
    └── types/
        └── chat.ts           # espejo de los Pydantic del backend
```

Regla: los **componentes** no llaman `fetch` directamente. Solo consumen el
hook `useChat`, que a su vez delega en `lib/services/*`.

## Instalación y ejecución

Requisitos: Node ≥ 18, pnpm.

```powershell
cd frontend
pnpm install
copy .env.local.example .env.local   # ajusta NEXT_PUBLIC_API_BASE_URL si hace falta
pnpm dev
```

El frontend escucha en <http://localhost:3000> y consulta el backend en
`NEXT_PUBLIC_API_BASE_URL` (por defecto `http://127.0.0.1:8000`).

## Backend requerido

Antes de chatear, el backend debe estar:

1. Corriendo: `python -m backend.main serve` (desde `../backend/`)
2. Ingerido: `curl -X POST http://127.0.0.1:8000/admin/ingest`
3. Entrenado: `curl -X POST http://127.0.0.1:8000/admin/train -H "Content-Type: application/json" -d "{\"epochs\": 8}"`

El header del chat muestra el estado del backend (online/offline + nº de chunks
+ si el modelo está entrenado).

## Scripts

| Script | Acción |
|--------|--------|
| `pnpm dev` | Dev server en :3000 con HMR |
| `pnpm build` | Build de producción |
| `pnpm start` | Sirve el build |
| `pnpm lint` | ESLint (next/core-web-vitals) |
| `pnpm typecheck` | `tsc --noEmit` |

## Por qué esta arquitectura

- **`lib/services/` aísla HTTP**: si mañana cambia el endpoint o se agrega
  auth, solo se toca `apiClient.ts`.
- **`lib/hooks/useChat`** centraliza el estado del chat (mensajes,
  cancelación de requests en vuelo, errores). Los componentes son tontos.
- **`components/ui/`** primitives reutilizables sin dependencias externas
  (sin shadcn) para mantener el bundle chico.
- **`components/chat/`** componentes específicos del dominio chat.
