import csv
import io
import zipfile
from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from app.core.exceptions import AppError

MIME_TYPES: dict[str, str] = {
    "csv": "text/csv",
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def render_report_export(
    report_title: str,
    sections: list[dict[str, Any]],
    fmt: Literal["pdf", "csv", "xlsx"],
) -> tuple[bytes, str]:
    """Render report sections into CSV, minimal PDF, or minimal XLSX bytes."""
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["title", "section", "content"])
        for sec in sections:
            writer.writerow([report_title, sec.get("title", ""), sec.get("content", "")])
        return buf.getvalue().encode("utf-8"), MIME_TYPES["csv"]

    if fmt == "pdf":
        lines = [report_title] + [
            f"{sec.get('title', '')}: {sec.get('content', '')}" for sec in sections
        ]
        text_body = " | ".join(lines).replace("(", "[").replace(")", "]")[:400]
        stream = f"BT /F1 11 Tf 40 750 Td ({text_body}) Tj ET"
        pdf_bytes = (
            "%PDF-1.4\n"
            "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
            "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
            "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            "/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
            f"4 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream endobj\n"
            "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
            "xref\n0 6\n0000000000 65535 f \n"
            "trailer << /Size 6 /Root 1 0 R >>\nstartxref\n0\n%%EOF\n"
        ).encode("latin-1", errors="replace")
        return pdf_bytes, MIME_TYPES["pdf"]

    if fmt == "xlsx":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="xml" ContentType="application/xml"/>'
                "</Types>",
            )
            rows_xml = "".join(
                f'<row><c t="inlineStr"><is><t>{sec.get("title", "")}</t></is></c>'
                f'<c t="inlineStr"><is><t>{sec.get("content", "")}</t></is></c></row>'
                for sec in sections
            )
            zf.writestr(
                "xl/worksheets/sheet1.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f"<sheetData>{rows_xml}</sheetData></worksheet>",
            )
        return buf.getvalue(), MIME_TYPES["xlsx"]

    raise ValueError(f"Unsupported export format: {fmt}")


class ManagedExportStore:
    """Workspace-isolated export storage returning opaque references (TOOL-004 §10.7)."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = (base_dir or Path("/tmp/zoriva_exports")).resolve()

    def _safe_target(self, workspace_id: UUID, export_id: UUID, ext: str) -> Path:
        if ext not in MIME_TYPES:
            raise AppError(code="INVALID_FORMAT", message="Unsupported export format.", status_code=400)
        ws_dir = (self.base_dir / str(workspace_id)).resolve()
        if not str(ws_dir).startswith(str(self.base_dir)):
            raise AppError(code="INVALID_PATH", message="Invalid export path.", status_code=400)
        ws_dir.mkdir(parents=True, exist_ok=True)
        return ws_dir / f"{export_id}.{ext}"

    def save_export(
        self, workspace_id: UUID, export_id: UUID, ext: str, content: bytes
    ) -> str:
        target = self._safe_target(workspace_id, export_id, ext)
        target.write_bytes(content)
        return f"exp:{export_id}"

    def read_export(self, workspace_id: UUID, export_id: UUID, ext: str) -> bytes:
        target = self._safe_target(workspace_id, export_id, ext)
        if not target.exists():
            raise AppError(code="RESOURCE_NOT_FOUND", message="Export file not found.", status_code=404)
        return target.read_bytes()
