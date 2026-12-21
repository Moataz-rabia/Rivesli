# =============================================================================
# Fichier: summaries.py
# Projet: Rivesli - Application de révision en français
# Description: Routes API pour la gestion des résumés (création, statut, export).
# =============================================================================
import re
import unicodedata

from fastapi import APIRouter, BackgroundTasks, File, UploadFile, status
from fastapi.responses import Response

from ...clients.pdf_export import render_summary_pdf
from ...schemas.summary import Fiche, SummaryOut
from ..deps import SummaryServiceDep

router = APIRouter(prefix="/api/summaries", tags=["summaries"])


@router.get("", response_model=list[SummaryOut])
async def list_summaries(service: SummaryServiceDep):
    return await service.list_summaries()


@router.post("", response_model=SummaryOut, status_code=status.HTTP_202_ACCEPTED)
async def create_summary(
    background_tasks: BackgroundTasks,
    service: SummaryServiceDep,
    file: UploadFile = File(...),  # noqa: B008
):
    data = await file.read()
    created = await service.create_from_pdf(file.filename or "", file.content_type, data)
    background_tasks.add_task(service.generate_summary, created["id"])
    return created


@router.get("/{summary_id}", response_model=SummaryOut)
async def get_summary(summary_id: str, service: SummaryServiceDep):
    return await service.get_summary(summary_id)


@router.post("/{summary_id}/open", status_code=status.HTTP_204_NO_CONTENT)
async def open_summary(summary_id: str, service: SummaryServiceDep):
    await service.mark_opened(summary_id)


@router.get("/{summary_id}/export.pdf")
async def export_summary(summary_id: str, service: SummaryServiceDep):
    summary = await service.get_summary(summary_id)
    fiche = Fiche.model_validate(summary.get("fiche") or {})
    pdf = render_summary_pdf(fiche)
    name = unicodedata.normalize("NFKD", fiche.titre or "resume")
    name = name.encode("ascii", "ignore").decode("ascii")
    name = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "resume"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'},
    )


@router.delete("/{summary_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_summary(summary_id: str, service: SummaryServiceDep):
    await service.delete_summary(summary_id)
