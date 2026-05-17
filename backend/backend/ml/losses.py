"""Pérdidas de entrenamiento."""
from __future__ import annotations

import torch
from torch import nn


def info_nce_loss(anchors: torch.Tensor, positives: torch.Tensor, temperature: float) -> torch.Tensor:
    """Symmetric InfoNCE. anchors/positives ya están L2-normalizados."""
    logits = anchors @ positives.T / temperature
    targets = torch.arange(anchors.size(0), device=anchors.device)
    loss_a = nn.functional.cross_entropy(logits, targets)
    loss_b = nn.functional.cross_entropy(logits.T, targets)
    return (loss_a + loss_b) * 0.5
