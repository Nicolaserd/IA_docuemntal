"""Endpoint de chat con historial."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import chat_service
from ..domain.conversation import Conversation, Message
from ..schemas.chat import ChatRequest, ChatResponse, SourceHit
from ..services.chat_service import ChatService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, svc: ChatService = Depends(chat_service)) -> ChatResponse:
    conv = Conversation(messages=[Message(role=m.role, text=m.text) for m in req.messages])
    try:
        reply = svc.reply(conv, top_k=req.top_k)
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return ChatResponse(
        reply=reply.text,
        in_domain=reply.in_domain,
        note=reply.note,
        hits=[
            SourceHit(
                score=h.score,
                procedure_code=h.chunk.procedure_code,
                procedure_title=h.chunk.procedure_title,
                document_code=h.chunk.document_code,
                document_name=h.chunk.document_name,
                document_type=h.chunk.document_type,
                version=h.chunk.version,
                source_file=h.chunk.source_file,
                chunk_index=h.chunk.chunk_index,
                text=h.chunk.text,
                url=h.chunk.url,
            )
            for h in reply.hits
        ],
    )
