"""End-to-end: ingest → train → chat con el dataset mini."""
from __future__ import annotations


def test_full_pipeline_returns_relevant_hits(isolated_settings):
    from backend.config import settings
    from backend.domain.conversation import Conversation, Message
    from backend.services.chat_service import ChatService
    from backend.state import get_state

    state = get_state()
    n = state.run_ingest()
    assert n > 0
    assert state.is_ingested

    result = state.run_train(epochs=3, batch_size=4)
    assert result.epochs == 3
    assert result.num_pairs > 0
    assert state.is_trained

    svc = ChatService(state=state, retrieval=state.retrieval, min_score=settings.min_score)
    conv = Conversation(messages=[Message(role="user", text="¿cómo se hace la rendición de cuentas?")])
    reply = svc.reply(conv, top_k=3)
    assert len(reply.hits) > 0
    top = reply.hits[0].chunk
    assert top.procedure_code in {"EPIP09", "EPIP02"}
    assert -1.0 <= reply.hits[0].score <= 1.0


def test_history_aware_chat(isolated_settings):
    from backend.config import settings
    from backend.domain.conversation import Conversation, Message
    from backend.services.chat_service import ChatService
    from backend.state import get_state

    state = get_state()
    state.run_ingest()
    state.run_train(epochs=2, batch_size=4)

    svc = ChatService(state=state, retrieval=state.retrieval, min_score=settings.min_score)
    # tres mensajes; el último depende del contexto anterior
    conv = Conversation(messages=[
        Message(role="user", text="estimación de ingresos y gastos"),
        Message(role="assistant", text="Encontré EPIP02..."),
        Message(role="user", text="¿qué formato uso?"),
    ])
    reply = svc.reply(conv, top_k=3)
    assert len(reply.hits) > 0


def test_artifacts_persisted_and_reloadable(isolated_settings):
    from backend.state import get_state, reset_state

    state = get_state()
    state.run_ingest()
    state.run_train(epochs=2, batch_size=4)
    assert isolated_settings.chunks_path.exists()
    assert isolated_settings.tokenizer_path.exists()
    assert isolated_settings.model_path.exists()
    assert isolated_settings.index_path.exists()

    reset_state()
    state2 = get_state()
    assert state2.is_ingested
    assert state2.is_trained
