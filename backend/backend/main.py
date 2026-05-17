"""CLI auxiliar: `python -m backend.main {ingest,train,serve,chat}`."""
from __future__ import annotations

import argparse
import logging
import sys

from .config import settings


def _cmd_ingest(_args: argparse.Namespace) -> int:
    from .state import get_state

    state = get_state()
    n = state.run_ingest()
    print(f"Ingestados {n} chunks ({state.num_documents()} documentos)")
    return 0


def _cmd_train(args: argparse.Namespace) -> int:
    from .state import get_state

    state = get_state()
    if not state.is_ingested:
        state.run_ingest()
    result = state.run_train(epochs=args.epochs, batch_size=args.batch_size, learning_rate=args.lr)
    print(f"Entrenamiento terminado: {result.epochs} epochs, loss final={result.final_loss:.4f}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("backend.api:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def _cmd_chat(args: argparse.Namespace) -> int:
    from .config import settings as cfg
    from .domain.conversation import Conversation, Message
    from .services.chat_service import ChatService
    from .state import get_state

    state = get_state()
    if not state.is_trained:
        print("El modelo no está entrenado. Ejecuta: python -m backend.main train", file=sys.stderr)
        return 1
    svc = ChatService(state=state, retrieval=state.retrieval, min_score=cfg.min_score)
    conv = Conversation(messages=[Message(role="user", text=args.message)])
    reply = svc.reply(conv, top_k=args.top_k)
    print(reply.text)
    for h in reply.hits:
        title = h.chunk.procedure_title or h.chunk.procedure_code or "?"
        print(f"  [{h.score:+.3f}] {title} — {h.chunk.source_file}")
        print(f"        {h.chunk.text[:200]}...")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser("backend")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("ingest", help="procesa data/ y guarda chunks")
    sp.set_defaults(func=_cmd_ingest)

    sp = sub.add_parser("train", help="entrena el encoder")
    sp.add_argument("--epochs", type=int, default=None)
    sp.add_argument("--batch-size", type=int, default=None)
    sp.add_argument("--lr", type=float, default=None)
    sp.set_defaults(func=_cmd_train)

    sp = sub.add_parser("serve", help="levanta el API FastAPI con uvicorn")
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8000)
    sp.add_argument("--reload", action="store_true")
    sp.set_defaults(func=_cmd_serve)

    sp = sub.add_parser("chat", help="manda un mensaje al chat desde la CLI")
    sp.add_argument("message")
    sp.add_argument("--top-k", type=int, default=settings.default_top_k)
    sp.set_defaults(func=_cmd_chat)
    return p


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
