"""Esquemas de los endpoints administrativos (ingest, train, stats)."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class TrainRequest(BaseModel):
    epochs: Optional[int] = Field(None, ge=1, le=200)
    batch_size: Optional[int] = Field(None, ge=2, le=256)
    learning_rate: Optional[float] = Field(None, gt=0, lt=1)


class TrainResponse(BaseModel):
    epochs: int
    final_loss: float
    history: list[dict[str, Any]]
    num_pairs: int


class StatsResponse(BaseModel):
    ingested: bool
    trained: bool
    num_chunks: int
    num_documents: int
    vocab_size: int
    embedding_dim: int
    artifacts_dir: str
