from datetime import UTC, datetime, timedelta

import pytest

from app.core.exceptions import (
    AiUnavailableError,
    BadRequestError,
    InvalidAiResponseError,
    NotFoundError,
    PdfTooLongError,
    QuotaExceededError,
    ScannedPdfError,
)
from app.services.summary_service import SummaryService
from tests.fakes import (
    OWNER_ID,
    VALID_FICHE,
    FakeAIClient,
    FakeQuotaService,
    FakeSummaryRepository,
)


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setattr("app.clients.pdf_storage.UPLOAD_DIR", tmp_path)
    monkeypatch.setattr("app.services.summary_service.extract_text", lambda data: "Texte de cours")
    return SummaryService(
        FakeSummaryRepository(),
        ai_client=FakeAIClient(),
        owner_id=OWNER_ID,
        quota_service=FakeQuotaService(),
    )


async def test_create_from_pdf_starts_with_en_cours(service):
    summary = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    assert summary["status"] == "en_cours"
    assert summary["error"] is None
    assert summary["error_code"] is None
    assert summary["fiche"] is None
    assert service._ai.calls == 0


async def test_quota_blocks_summary_creation(service):
    service._quota = FakeQuotaService(blocked=True)
    with pytest.raises(QuotaExceededError):
        await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")


async def test_generate_summary_marks_ready(service):
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    await service.generate_summary(created["id"])
    summary = await service.get_summary(created["id"])
    assert summary["status"] == "pret"
    assert summary["error"] is None
    assert summary["fiche"]["titre"] == VALID_FICHE["titre"]
    assert summary["titre"] == VALID_FICHE["titre"]
    assert summary["completed_at"] is not None
    assert service._ai.calls == 1


async def test_transient_error_is_persisted(service):
    service._ai = FakeAIClient([AiUnavailableError(), VALID_FICHE])
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    await service.generate_summary(created["id"])
    summary = await service.get_summary(created["id"])
    assert summary["status"] == "echec"
    assert summary["error_code"] == "service_ia_indisponible"
    assert service._ai.calls == 1


async def test_invalid_json_marks_failure(service):
    service._ai = FakeAIClient([InvalidAiResponseError()])
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    await service.generate_summary(created["id"])
    summary = await service.get_summary(created["id"])
    assert summary["status"] == "echec"
    assert summary["error_code"] == "reponse_invalide"


async def test_timeout_marks_failure(service):
    service._ai = FakeAIClient([AiUnavailableError()])
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    await service.generate_summary(created["id"])
    summary = await service.get_summary(created["id"])
    assert summary["status"] == "echec"
    assert "momentanément indisponible" in summary["error"]


async def test_scanned_pdf_marks_failure(service, monkeypatch):
    def scanned(_data):
        raise ScannedPdfError()

    monkeypatch.setattr("app.services.summary_service.extract_text", scanned)
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    await service.generate_summary(created["id"])
    summary = await service.get_summary(created["id"])
    assert summary["status"] == "echec"
    assert summary["error_code"] == "pdf_scanne"
    assert "scanné" in summary["error"]


async def test_reject_non_pdf(service):
    with pytest.raises(BadRequestError):
        await service.create_from_pdf("cours.txt", "text/plain", b"hello")


async def test_reject_empty_pdf(service):
    with pytest.raises(BadRequestError):
        await service.create_from_pdf("vide.pdf", "application/pdf", b"")


async def test_reject_oversized_pdf(service, monkeypatch):
    monkeypatch.setattr("app.services.summary_service.settings.upload_max_mb", 0)
    with pytest.raises(PdfTooLongError):
        await service.create_from_pdf("gros.pdf", "application/pdf", b"%PDF-1.4")


async def test_recover_stale_summaries(service):
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    old = datetime.now(UTC) - timedelta(minutes=11)
    await service._repo.update(OWNER_ID, created["id"], {"created_at": old})
    count = await service.recover_stale_summaries()
    assert count == 1
    summary = await service.get_summary(created["id"])
    assert summary["status"] == "echec"
    assert "interrompue" in summary["error"]


async def test_get_unknown_summary_raises(service):
    with pytest.raises(NotFoundError):
        await service.get_summary("missing")


async def test_mark_opened_sets_last_opened_at(service):
    created = await service.create_from_pdf("cours.pdf", "application/pdf", b"%PDF-1.4 fake")
    await service.mark_opened(created["id"])

    summary = await service.get_summary(created["id"])
    assert summary["last_opened_at"] is not None


async def test_mark_opened_unknown_summary_raises(service):
    with pytest.raises(NotFoundError):
        await service.mark_opened("missing")
