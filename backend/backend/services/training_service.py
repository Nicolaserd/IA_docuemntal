"""Servicio de entrenamiento del encoder con InfoNCE."""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
import torch
from torch.utils.data import DataLoader

from ..domain.chunk import Chunk
from ..ml.dataset import ContrastivePairsDataset, collate
from ..ml.encoder import EncoderConfig, TextEncoder
from ..ml.losses import info_nce_loss
from ..ml.tokenizer import WordTokenizer
from ..repositories.model_repository import ModelRepository
from ..repositories.tokenizer_repository import TokenizerRepository

logger = logging.getLogger(__name__)


@dataclass
class TrainResult:
    epochs: int
    final_loss: float
    history: list[dict[str, Any]]
    num_pairs: int


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class TrainingService:
    def __init__(
        self,
        tokenizer_repo: TokenizerRepository,
        model_repo: ModelRepository,
        vocab_size: int,
        max_seq_len: int,
        embedding_dim: int,
        num_layers: int,
        num_heads: int,
        feedforward_dim: int,
        dropout: float,
        projection_dim: int,
        learning_rate: float,
        weight_decay: float,
        temperature: float,
        epochs: int,
        batch_size: int,
        seed: int,
    ):
        self.tokenizer_repo = tokenizer_repo
        self.model_repo = model_repo
        self.vocab_size = vocab_size
        self.max_seq_len = max_seq_len
        self.embedding_dim = embedding_dim
        self.num_layers = num_layers
        self.num_heads = num_heads
        self.feedforward_dim = feedforward_dim
        self.dropout = dropout
        self.projection_dim = projection_dim
        self.learning_rate = learning_rate
        self.weight_decay = weight_decay
        self.temperature = temperature
        self.epochs = epochs
        self.batch_size = batch_size
        self.seed = seed

    def fit_tokenizer(self, chunks: list[Chunk]) -> WordTokenizer:
        tokenizer = WordTokenizer(vocab_size=self.vocab_size).fit(c.text for c in chunks)
        self.tokenizer_repo.save(tokenizer)
        return tokenizer

    def train(
        self,
        chunks: list[Chunk],
        tokenizer: WordTokenizer,
        *,
        epochs: Optional[int] = None,
        batch_size: Optional[int] = None,
        learning_rate: Optional[float] = None,
        device: Optional[str] = None,
    ) -> tuple[TextEncoder, TrainResult]:
        _set_seed(self.seed)
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info("Entrenando en device=%s", device)

        epochs = epochs if epochs is not None else self.epochs
        batch_size = batch_size if batch_size is not None else self.batch_size
        learning_rate = learning_rate if learning_rate is not None else self.learning_rate

        dataset = ContrastivePairsDataset(
            chunks=chunks,
            tokenizer=tokenizer,
            max_seq_len=self.max_seq_len,
            seed=self.seed,
        )
        effective_batch = max(2, min(batch_size, len(dataset)))
        loader = DataLoader(
            dataset,
            batch_size=effective_batch,
            shuffle=True,
            collate_fn=collate,
            drop_last=len(dataset) >= effective_batch * 2,
        )

        config = EncoderConfig(
            vocab_size=len(tokenizer),
            max_seq_len=self.max_seq_len,
            embedding_dim=self.embedding_dim,
            num_layers=self.num_layers,
            num_heads=self.num_heads,
            feedforward_dim=self.feedforward_dim,
            dropout=self.dropout,
            projection_dim=self.projection_dim,
            pad_id=tokenizer.pad_id,
        )
        model = TextEncoder(config).to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=self.weight_decay)

        history: list[dict[str, Any]] = []
        final_loss = float("nan")
        for epoch in range(1, epochs + 1):
            model.train()
            losses: list[float] = []
            for anchors, positives in loader:
                anchors = anchors.to(device)
                positives = positives.to(device)
                z_a = model(anchors)
                z_p = model(positives)
                loss = info_nce_loss(z_a, z_p, self.temperature)
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                optimizer.step()
                losses.append(loss.item())
            avg = float(np.mean(losses)) if losses else float("nan")
            final_loss = avg
            history.append({"epoch": epoch, "loss": avg, "num_batches": len(losses)})
            logger.info("epoch=%d loss=%.4f", epoch, avg)
            dataset.resample()

        self.model_repo.save(model)
        return model, TrainResult(
            epochs=epochs,
            final_loss=final_loss,
            history=history,
            num_pairs=len(dataset),
        )
