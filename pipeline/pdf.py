from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass(frozen=True)
class PageContent:
    page_number: int
    text: str
    tables: list[list[list[str | None]]]


def extract_pdf(pdf_path: Path) -> list[PageContent]:
    """Extract page-aware text and tables from a PDF."""
    pages: list[PageContent] = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            pages.append(
                PageContent(
                    page_number=page_number,
                    text=page.extract_text() or "",
                    tables=page.extract_tables() or [],
                )
            )

    if not pages:
        raise ValueError(f"PDF contains no pages: {pdf_path}")

    if not any(page.text.strip() or page.tables for page in pages):
        raise ValueError(
            f"No text or tables were extracted from {pdf_path}. "
            "The file may require OCR."
        )

    return pages


def format_document(pages: list[PageContent]) -> str:
    """Format extracted content while preserving page and table boundaries."""
    sections: list[str] = []

    for page in pages:
        parts = [f"=== PAGE {page.page_number} ===", "TEXT:", page.text.strip()]

        for table_number, table in enumerate(page.tables, start=1):
            parts.append(f"TABLE {table_number}:")
            for row in table:
                cleaned = [(cell or "").replace("\n", " ").strip() for cell in row]
                parts.append(" | ".join(cleaned))

        sections.append("\n".join(parts))

    return "\n\n".join(sections)
