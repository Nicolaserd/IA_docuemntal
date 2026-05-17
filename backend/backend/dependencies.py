"""FastAPI dependency providers.

Los routers usan estos `Depends(...)` para recibir servicios listos en
sus handlers. Mantiene los routers libres de lógica de wiring.
"""
from __future__ import annotations

from fastapi import Depends

from .config import settings
from .services.chat_service import ChatService
from .services.retrieval_service import RetrievalService
from .state import AppState, get_state


def app_state() -> AppState:
    return get_state()


def retrieval_service(state: AppState = Depends(app_state)) -> RetrievalService:
    return state.retrieval


def chat_service(state: AppState = Depends(app_state)) -> ChatService:
    return ChatService(state=state, retrieval=state.retrieval, min_score=settings.min_score)
