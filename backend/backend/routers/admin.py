"""Endpoints administrativos: ingest, train, stats."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..config import settings
from ..dependencies import app_state
from ..schemas.admin import StatsResponse, TrainRequest, TrainResponse
from ..state import AppState

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=StatsResponse)
def stats(state: AppState = Depends(app_state)) -> StatsResponse:
    return StatsResponse(
        ingested=state.is_ingested,
        trained=state.is_trained,
        num_chunks=len(state.chunks),
        num_documents=state.num_documents(),
        vocab_size=len(state.tokenizer) if state.tokenizer else 0,
        embedding_dim=settings.projection_dim,
        artifacts_dir=str(settings.artifacts_dir),
    )


@router.post("/ingest")
def ingest(state: AppState = Depends(app_state)) -> dict:
    try:
        n = state.run_ingest()
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"num_chunks": n, "num_documents": state.num_documents()}


@router.post("/train", response_model=TrainResponse)
def train(req: TrainRequest, state: AppState = Depends(app_state)) -> TrainResponse:
    try:
        result = state.run_train(
            epochs=req.epochs,
            batch_size=req.batch_size,
            learning_rate=req.learning_rate,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return TrainResponse(
        epochs=result.epochs,
        final_loss=result.final_loss,
        history=result.history,
        num_pairs=result.num_pairs,
    )
