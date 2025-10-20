from __future__ import annotations

from typing import Dict


class PDFProcessor:
    """Service providing PDF extraction utilities."""

    def extract_text(self, pdf_path: str) -> Dict:
        """Extract text from PDF using PyMuPDF if available; fallback to mock."""
        try:  # pragma: no cover - optional dependency
            import fitz  # type: ignore

            doc = fitz.open(pdf_path)
            pages_data = []
            full_text = ""
            for page_num, page in enumerate(doc, 1):
                page_text = page.get_text()
                full_text += page_text
                pages_data.append({
                    "page_num": page_num,
                    "text": page_text,
                    "bbox": list(page.rect),
                })

            return {
                "text": full_text,
                "pages": pages_data,
                "metadata": {
                    "total_pages": len(doc),
                    "title": doc.metadata.get("title", ""),
                },
                "confidence": 0.95,
            }
        except Exception:
            # fallback mock for environments without PyMuPDF
            return {
                "text": "",
                "pages": [],
                "metadata": {"total_pages": 0, "title": ""},
                "confidence": 0.5,
            }

    def extract_tables(self, pdf_path: str) -> Dict:
        """Extract tables from PDF using pdfplumber when available."""
        try:  # pragma: no cover - optional dependency
            import pdfplumber  # type: ignore

            tables = []
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    for table in page.extract_tables() or []:
                        tables.append({"page": page_num, "data": table})
            return {"tables": tables, "count": len(tables)}
        except Exception:
            return {"tables": [], "count": 0}
