from backend.repositories.data_source_repository import DataSourceRepository


def test_ingest_extracts_known_sources(tiny_data_dir):
    docs = DataSourceRepository(tiny_data_dir).load_all()
    sources = {d.source_file for d in docs}
    assert "main_items.csv" in sources
    assert "related_documents.csv" in sources
    assert "planeacion.json" in sources
    assert any(s.startswith("pages/") for s in sources)


def test_ingest_extracts_procedure_codes(tiny_data_dir):
    docs = DataSourceRepository(tiny_data_dir).load_all()
    codes = {d.procedure_code for d in docs if d.procedure_code}
    assert "EPIP02" in codes
    assert "EPIP09" in codes


def test_ingest_text_is_clean(tiny_data_dir):
    docs = DataSourceRepository(tiny_data_dir).load_all()
    for d in docs:
        assert "\n" not in d.text
        assert len(d.text) > 0


def test_ingest_metadata_on_related_rows(tiny_data_dir):
    docs = DataSourceRepository(tiny_data_dir).load_all()
    related = [d for d in docs if d.source_file == "related_documents.csv"]
    assert any(d.document_code == "ADOF001" and d.document_type == "FORMATOS" for d in related)
    assert any(d.document_code == "EPIG004" for d in related)
