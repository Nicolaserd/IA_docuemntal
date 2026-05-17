"""Configuración global del backend.

Hiperparámetros y rutas centralizados. Sobreescribibles por variables de entorno
para no tocar código al cambiar de máquina o experimentar.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    return int(raw) if raw is not None and raw != "" else default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    return float(raw) if raw is not None and raw != "" else default


def _env_path(name: str, default: Path) -> Path:
    raw = os.environ.get(name)
    return Path(raw) if raw else default


# _THIS_FILE = .../IA/backend/backend/config.py
# parents[0]=backend pkg, parents[1]=backend root, parents[2]=IA root
_THIS_FILE = Path(__file__).resolve()
BACKEND_ROOT = _THIS_FILE.parents[1]      # .../IA/backend
REPO_ROOT = _THIS_FILE.parents[2]         # .../IA
DEFAULT_DATA_DIR = REPO_ROOT / "data"     # .../IA/data
DEFAULT_ARTIFACTS_DIR = BACKEND_ROOT / "artifacts"  # .../IA/backend/artifacts


@dataclass
class Settings:
    # Rutas
    data_dir: Path = field(default_factory=lambda: _env_path("BACKEND_DATA_DIR", DEFAULT_DATA_DIR))
    artifacts_dir: Path = field(default_factory=lambda: _env_path("BACKEND_ARTIFACTS_DIR", DEFAULT_ARTIFACTS_DIR))

    # Chunking
    chunk_size_words: int = field(default_factory=lambda: _env_int("BACKEND_CHUNK_SIZE", 180))
    chunk_overlap_words: int = field(default_factory=lambda: _env_int("BACKEND_CHUNK_OVERLAP", 40))
    min_chunk_words: int = field(default_factory=lambda: _env_int("BACKEND_MIN_CHUNK", 20))

    # Tokenizer
    vocab_size: int = field(default_factory=lambda: _env_int("BACKEND_VOCAB_SIZE", 12000))
    max_seq_len: int = field(default_factory=lambda: _env_int("BACKEND_MAX_SEQ_LEN", 192))

    # Modelo
    embedding_dim: int = field(default_factory=lambda: _env_int("BACKEND_EMB_DIM", 128))
    num_layers: int = field(default_factory=lambda: _env_int("BACKEND_LAYERS", 2))
    num_heads: int = field(default_factory=lambda: _env_int("BACKEND_HEADS", 4))
    feedforward_dim: int = field(default_factory=lambda: _env_int("BACKEND_FF_DIM", 256))
    dropout: float = field(default_factory=lambda: _env_float("BACKEND_DROPOUT", 0.1))
    projection_dim: int = field(default_factory=lambda: _env_int("BACKEND_PROJ_DIM", 128))

    # Entrenamiento
    batch_size: int = field(default_factory=lambda: _env_int("BACKEND_BATCH", 32))
    epochs: int = field(default_factory=lambda: _env_int("BACKEND_EPOCHS", 8))
    learning_rate: float = field(default_factory=lambda: _env_float("BACKEND_LR", 3e-4))
    weight_decay: float = field(default_factory=lambda: _env_float("BACKEND_WD", 1e-4))
    temperature: float = field(default_factory=lambda: _env_float("BACKEND_TAU", 0.07))
    seed: int = field(default_factory=lambda: _env_int("BACKEND_SEED", 42))

    # Retrieval
    default_top_k: int = field(default_factory=lambda: _env_int("BACKEND_TOP_K", 5))
    min_score: float = field(default_factory=lambda: _env_float("BACKEND_MIN_SCORE", 0.15))

    @property
    def chunks_path(self) -> Path:
        return self.artifacts_dir / "chunks.json"

    @property
    def tokenizer_path(self) -> Path:
        return self.artifacts_dir / "tokenizer.json"

    @property
    def model_path(self) -> Path:
        return self.artifacts_dir / "model.pt"

    @property
    def index_path(self) -> Path:
        return self.artifacts_dir / "index.pt"

    def ensure_dirs(self) -> None:
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
