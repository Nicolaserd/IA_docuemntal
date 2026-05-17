"""Orquesta: data_source_repo → chunking → chunk_repo (persiste)."""
from __future__ import annotations

import logging

from ..domain.chunk import Chunk
from ..repositories.chunk_repository import ChunkRepository
from ..repositories.data_source_repository import DataSourceRepository
from .chunking_service import ChunkingService

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(
        self,
        data_source_repo: DataSourceRepository,
        chunk_repo: ChunkRepository,
        chunking: ChunkingService,
    ):
        self.data_source_repo = data_source_repo
        self.chunk_repo = chunk_repo
        self.chunking = chunking

    def run(self) -> list[Chunk]:
        docs = self.data_source_repo.load_all()
        chunks = self.chunking.chunk(docs)
        self.chunk_repo.save(chunks)
        logger.info("Ingestados %d chunks (de %d documentos)", len(chunks), len(docs))
        return chunks
