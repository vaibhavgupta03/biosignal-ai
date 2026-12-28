"""Downloadable analysis report endpoints (PDF, Markdown, RR CSV, Features CSV, JSON)."""

from typing import Literal
from fastapi import APIRouter, HTTPException, Response

from ..core.reports.generator import (
    render_features_csv,
    render_json_report,
    render_markdown_report,
    render_pdf_report,
    render_rr_csv,
)
from ..db.store import store

router = APIRouter(tags=["Reports"])


@router.get("/recordings/{analysis_id}/report")
def download_report(
    analysis_id: str,
    fmt: Literal["pdf", "md", "csv", "features_csv", "json"] = "pdf",
) -> Response:
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis recording not found.")

    base_name = f"biosignal_{analysis_id[:8]}"
    if fmt == "pdf":
        data = render_pdf_report(record)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{base_name}.pdf"'},
        )
    if fmt == "md":
        text = render_markdown_report(record)
        return Response(
            content=text,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{base_name}.md"'},
        )
    if fmt == "csv":
        text = render_rr_csv(record)
        return Response(
            content=text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{base_name}_rr.csv"'},
        )
    if fmt == "features_csv":
        text = render_features_csv(record)
        return Response(
            content=text,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{base_name}_features.csv"'},
        )
    text = render_json_report(record)
    return Response(
        content=text,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{base_name}.json"'},
    )
