from pathlib import Path
from backend.document_loader import extract_sections


def test_extracts_utf8_text_file(tmp_path: Path):
    sample = tmp_path / "notes.txt"
    sample.write_text("RAG combines retrieval with generation.\nEmbeddings represent text as vectors.", encoding="utf-8")

    sections = extract_sections(sample)

    assert len(sections) == 1
    assert "retrieval with generation" in sections[0].text
    assert sections[0].metadata == {}


def test_empty_text_file_reports_no_text(tmp_path: Path):
    sample = tmp_path / "empty.txt"
    sample.write_text("   \n", encoding="utf-8")

    try:
        extract_sections(sample)
        assert False, "Expected an error for an empty file"
    except ValueError as exc:
        assert "No selectable text" in str(exc)
