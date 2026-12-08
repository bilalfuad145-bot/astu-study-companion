"""Extract text from supported study/document formats."""
from dataclasses import dataclass
from pathlib import Path
import csv
import io


@dataclass
class ExtractedSection:
    text: str
    metadata: dict


def _clean(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.replace("\x00", " ").splitlines()).strip()


def _read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("The text file encoding is not supported. Save it as UTF-8 and upload again.")


def extract_sections(path: Path) -> list[ExtractedSection]:
    """Return text sections with source-location metadata where available."""
    extension = path.suffix.lower()
    sections: list[ExtractedSection] = []

    if extension == ".pdf":
        import fitz
        with fitz.open(path) as pdf:
            if pdf.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported.")
            for page_index, page in enumerate(pdf, start=1):
                text = _clean(page.get_text("text"))
                if text:
                    sections.append(ExtractedSection(text, {"page_number": page_index}))

    elif extension == ".docx":
        from docx import Document as WordDocument
        document = WordDocument(path)
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        text = _clean("\n".join(parts))
        if text:
            sections.append(ExtractedSection(text, {}))

    elif extension == ".pptx":
        from pptx import Presentation
        presentation = Presentation(path)
        for slide_number, slide in enumerate(presentation.slides, start=1):
            parts = []
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text.strip():
                    parts.append(shape.text)
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        parts.append(" | ".join(cell.text for cell in row.cells))
            text = _clean("\n".join(parts))
            if text:
                sections.append(ExtractedSection(text, {"page_number": slide_number, "location": f"Slide {slide_number}"}))

    elif extension == ".xlsx":
        from openpyxl import load_workbook
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            for sheet in workbook.worksheets:
                rows = []
                for row in sheet.iter_rows(values_only=True):
                    values = [str(value).strip() for value in row if value is not None and str(value).strip()]
                    if values:
                        rows.append(" | ".join(values))
                text = _clean("\n".join(rows))
                if text:
                    sections.append(ExtractedSection(text, {"location": f"Sheet: {sheet.title}"}))
        finally:
            workbook.close()

    elif extension == ".csv":
        raw = _read_text_file(path)
        try:
            rows = list(csv.reader(io.StringIO(raw)))
            text = _clean("\n".join(" | ".join(cell.strip() for cell in row) for row in rows))
        except csv.Error as exc:
            raise ValueError(f"Could not read the CSV file: {exc}") from exc
        if text:
            sections.append(ExtractedSection(text, {}))

    elif extension in {".txt", ".md"}:
        text = _clean(_read_text_file(path))
        if text:
            sections.append(ExtractedSection(text, {}))

    else:
        raise ValueError(f"Unsupported file type: {extension or 'unknown'}")

    if not sections:
        raise ValueError(
            "No selectable text was found. For PDFs, check whether the file is scanned/image-only; OCR is not included in this version."
        )
    return sections
