from backend.domain.document import RawDocument
from backend.repositories.chunk_repository import ChunkRepository
from backend.services.chunking_service import ChunkingService


def _doc(text: str, code: str = "EPIP02") -> RawDocument:
    return RawDocument(
        source_file="x.html", kind="html", text=text, procedure_code=code,
    )


def test_chunk_short_document_kept_as_single_chunk():
    svc = ChunkingService(chunk_size=50, overlap=10, min_chunk_words=5)
    chunks = svc.chunk([_doc("hola mundo")])
    assert len(chunks) == 1
    assert chunks[0].text == "hola mundo"


def test_chunk_long_document_split_with_overlap():
    text = " ".join(f"w{i}" for i in range(120))
    svc = ChunkingService(chunk_size=40, overlap=10, min_chunk_words=5)
    chunks = svc.chunk([_doc(text)])
    assert len(chunks) >= 3
    first_words = chunks[0].text.split()[-10:]
    second_start = chunks[1].text.split()[:10]
    assert first_words == second_start


def test_chunk_metadata_propagates():
    svc = ChunkingService(chunk_size=20, overlap=5, min_chunk_words=3)
    chunks = svc.chunk([_doc("procedimiento " * 50, code="EPIP09")])
    assert all(c.procedure_code == "EPIP09" for c in chunks)
    assert all(c.source_file == "x.html" for c in chunks)
    assert all(c.chunk_id.startswith("chk_") for c in chunks)


def test_chunks_roundtrip(tmp_path):
    svc = ChunkingService(chunk_size=20, overlap=5, min_chunk_words=3)
    chunks = svc.chunk([_doc("uno dos tres cuatro cinco seis")])
    repo = ChunkRepository(tmp_path / "chunks.json")
    repo.save(chunks)
    loaded = repo.load()
    assert [c.text for c in loaded] == [c.text for c in chunks]
    assert loaded[0].chunk_id == chunks[0].chunk_id
