"""AppState: holder centralizado del estado mutable del backend.

Mantiene en memoria tokenizer + modelo + chunks + retrieval (índice).
Los servicios reciben este AppState (vía Depends en FastAPI) y lo mutan
únicamente a través de las operaciones de alto nivel `ingest()` y `train()`.
"""
from __future__ import annotations

import logging
import threading
from typing import Optional

from .config import Settings
from .domain.chunk import Chunk
from .ml.encoder import TextEncoder
from .ml.tokenizer import WordTokenizer
from .repositories.chunk_repository import ChunkRepository
from .repositories.data_source_repository import DataSourceRepository
from .repositories.index_repository import IndexRepository
from .repositories.model_repository import ModelRepository
from .repositories.tokenizer_repository import TokenizerRepository
from .services.chunking_service import ChunkingService
from .services.ingestion_service import IngestionService
from .services.retrieval_service import RetrievalService
from .services.training_service import TrainResult, TrainingService

logger = logging.getLogger(__name__)


class AppState:
    """Composición de repositorios + servicios + estado en RAM."""

    def __init__(self, settings: Settings):
        self.settings = settings
        # repositorios
        self.data_source_repo = DataSourceRepository(settings.data_dir)
        self.chunk_repo = ChunkRepository(settings.chunks_path)
        self.tokenizer_repo = TokenizerRepository(settings.tokenizer_path)
        self.model_repo = ModelRepository(settings.model_path)
        self.index_repo = IndexRepository(settings.index_path)
        # servicios
        self.chunking = ChunkingService(
            chunk_size=settings.chunk_size_words,
            overlap=settings.chunk_overlap_words,
            min_chunk_words=settings.min_chunk_words,
        )
        self.ingestion = IngestionService(
            data_source_repo=self.data_source_repo,
            chunk_repo=self.chunk_repo,
            chunking=self.chunking,
        )
        self.training = TrainingService(
            tokenizer_repo=self.tokenizer_repo,
            model_repo=self.model_repo,
            vocab_size=settings.vocab_size,
            max_seq_len=settings.max_seq_len,
            embedding_dim=settings.embedding_dim,
            num_layers=settings.num_layers,
            num_heads=settings.num_heads,
            feedforward_dim=settings.feedforward_dim,
            dropout=settings.dropout,
            projection_dim=settings.projection_dim,
            learning_rate=settings.learning_rate,
            weight_decay=settings.weight_decay,
            temperature=settings.temperature,
            epochs=settings.epochs,
            batch_size=settings.batch_size,
            seed=settings.seed,
        )
        self.retrieval = RetrievalService(
            index_repo=self.index_repo,
            max_seq_len=settings.max_seq_len,
        )
        # estado mutable
        self.chunks: list[Chunk] = []
        self.tokenizer: Optional[WordTokenizer] = None
        self.model: Optional[TextEncoder] = None
        self._lock = threading.Lock()

    # ---------------------------------------------------- propiedades
    @property
    def is_ingested(self) -> bool:
        return bool(self.chunks)

    @property
    def is_trained(self) -> bool:
        return self.model is not None and self.tokenizer is not None and self.retrieval.is_ready()

    def num_documents(self) -> int:
        return len({c.source_file for c in self.chunks})

    # ---------------------------------------------------- operaciones
    def run_ingest(self) -> int:
        with self._lock:
            self.chunks = self.ingestion.run()
            # invalidamos modelo/índice: cambió la data
            self.tokenizer = None
            self.model = None
            self.retrieval.embeddings = None
            self.retrieval.chunks = []
        return len(self.chunks)

    def run_train(
        self,
        epochs: Optional[int] = None,
        batch_size: Optional[int] = None,
        learning_rate: Optional[float] = None,
    ) -> TrainResult:
        with self._lock:
            if not self.chunks:
                if self.chunk_repo.exists():
                    self.chunks = self.chunk_repo.load()
                else:
                    raise RuntimeError("No hay datos ingeridos. Llama /admin/ingest primero.")
            tokenizer = self.training.fit_tokenizer(self.chunks)
            self.tokenizer = tokenizer
            model, result = self.training.train(
                self.chunks,
                tokenizer,
                epochs=epochs,
                batch_size=batch_size,
                learning_rate=learning_rate,
            )
            self.model = model
            self.retrieval.build_index(model, tokenizer, self.chunks)
        return result

    def bootstrap(self) -> None:
        """Restaura estado desde artefactos en disco al arrancar."""
        s = self.settings
        if self.chunk_repo.exists():
            try:
                self.chunks = self.chunk_repo.load()
                logger.info("Chunks cargados: %d", len(self.chunks))
            except Exception as e:  # noqa: BLE001
                logger.warning("No se pudieron cargar chunks: %s", e)
        if self.tokenizer_repo.exists():
            try:
                self.tokenizer = self.tokenizer_repo.load()
            except Exception as e:  # noqa: BLE001
                logger.warning("No se pudo cargar tokenizer: %s", e)
        if self.model_repo.exists() and self.tokenizer is not None:
            try:
                self.model = self.model_repo.load()
            except Exception as e:  # noqa: BLE001
                logger.warning("No se pudo cargar modelo: %s", e)
        if self.index_repo.exists() and self.chunks and self.model is not None:
            try:
                self.retrieval.load_index(self.chunks)
            except Exception as e:  # noqa: BLE001
                logger.warning("No se pudo cargar índice: %s", e)


# ------------------------------------------------- singleton de proceso
_singleton: Optional[AppState] = None
_singleton_lock = threading.Lock()


def get_state(settings: Optional[Settings] = None) -> AppState:
    """Acceso al singleton. En tests llamar a `reset_state()` entre casos."""
    global _singleton
    with _singleton_lock:
        if _singleton is None:
            from .config import settings as default_settings
            _singleton = AppState(settings or default_settings)
            _singleton.bootstrap()
        return _singleton


def reset_state() -> None:
    global _singleton
    with _singleton_lock:
        _singleton = None
