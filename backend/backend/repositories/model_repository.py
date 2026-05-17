"""Persistencia del encoder PyTorch (state_dict + config)."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import torch

from ..ml.encoder import EncoderConfig, TextEncoder


class ModelRepository:
    def __init__(self, path: Path):
        self.path = Path(path)

    def exists(self) -> bool:
        return self.path.exists()

    def save(self, model: TextEncoder) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {"state_dict": model.state_dict(), "config": model.config.to_dict()},
            self.path,
        )

    def load(self, device: Optional[str] = None) -> TextEncoder:
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        payload = torch.load(self.path, map_location=device, weights_only=False)
        config = EncoderConfig(**payload["config"])
        model = TextEncoder(config).to(device)
        model.load_state_dict(payload["state_dict"])
        model.eval()
        return model
