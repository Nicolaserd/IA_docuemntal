"""Orquestador de chat con historial.

Recibe la conversación completa, combina los últimos mensajes del usuario
para formar una query enriquecida y delega en RetrievalService. La respuesta
es estructurada (NO generativa): un mensaje del asistente que cita los hits
de mayor score, marcando in-domain según `min_score`.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..domain.chunk import Chunk
from ..domain.conversation import Conversation, Message
from ..state import AppState
from .retrieval_service import RetrievalService


@dataclass
class RetrievalHit:
    score: float
    chunk: Chunk


@dataclass
class ChatReply:
    text: str
    hits: list[RetrievalHit]
    in_domain: bool
    note: str | None


def _compose_query(conversation: Conversation, history_window: int = 3) -> str:
    """Combina los últimos N user-messages para que preguntas tipo 'y eso?'
    sigan teniendo señal del tema previo. Da más peso a la última al ponerla
    al final (mean-pool del encoder pondera por igual, pero el lector humano
    también ve la combinación)."""
    user_msgs = conversation.user_messages()[-history_window:]
    if not user_msgs:
        return ""
    return " ".join(m.text for m in user_msgs)


def _build_assistant_text(hits: list[RetrievalHit], in_domain: bool) -> str:
    if not in_domain or not hits:
        return (
            "No encontré información relevante en los documentos de planeación "
            "institucional para esa pregunta. Solo puedo responder con base "
            "en la data cargada de la Universidad de Cundinamarca."
        )
    top = hits[0]
    base = (
        f"Según los documentos de planeación institucional, lo más relevante es "
        f"{top.chunk.procedure_code or 'el procedimiento citado'}"
    )
    if top.chunk.procedure_title:
        base += f" ({top.chunk.procedure_title})"
    base += f". Encontré {len(hits)} fuente(s) ordenada(s) por relevancia."
    return base


class ChatService:
    def __init__(self, state: AppState, retrieval: RetrievalService, min_score: float):
        self.state = state
        self.retrieval = retrieval
        self.min_score = min_score

    def reply(
        self,
        conversation: Conversation,
        top_k: int,
    ) -> ChatReply:
        if not self.state.is_trained:
            raise RuntimeError("El modelo no está entrenado. Ejecuta /admin/train primero.")
        if not self.retrieval.is_ready():
            raise RuntimeError("El índice no está cargado. Ejecuta /admin/train primero.")

        last_user = conversation.last_user()
        if last_user is None or not last_user.text.strip():
            return ChatReply(
                text="No recibí ninguna pregunta del usuario.",
                hits=[],
                in_domain=False,
                note="empty_input",
            )

        query = _compose_query(conversation)
        assert self.state.model is not None and self.state.tokenizer is not None
        q_vec = self.retrieval.encode_query(query, self.state.model, self.state.tokenizer)
        results = self.retrieval.search(q_vec, top_k=top_k)

        hits = [RetrievalHit(score=r.score, chunk=r.chunk) for r in results]
        best = hits[0].score if hits else 0.0
        in_domain = best >= self.min_score
        note = None
        if not in_domain:
            note = (
                "La pregunta parece estar fuera del dominio de planeación "
                "institucional de la UdeC."
            )
        return ChatReply(
            text=_build_assistant_text(hits, in_domain),
            hits=hits,
            in_domain=in_domain,
            note=note,
        )

    @staticmethod
    def conversation_from_messages(payload: list[Message]) -> Conversation:
        return Conversation(messages=list(payload))
