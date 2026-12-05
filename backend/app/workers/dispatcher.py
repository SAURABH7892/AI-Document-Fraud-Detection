"""Task dispatcher supporting Celery and concurrent local thread pool."""
import logging
from concurrent.futures import ThreadPoolExecutor

from backend.app.core.config import settings

logger = logging.getLogger(__name__)
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="docshield_worker")


def _mark_job_failed(db, document_id: str, exc: Exception) -> None:
    """Persist a failure state even when importing/running the worker fails."""
    try:
        from backend.app.models.entities import Document, VerificationJob

        job = (
            db.query(VerificationJob)
            .filter(VerificationJob.document_id == document_id)
            .order_by(VerificationJob.created_at.desc())
            .first()
        )
        doc = db.query(Document).filter(Document.id == document_id).first()

        if job:
            job.status = "FAILED"
            job.current_stage = "FAILED"
            job.error_message = f"{type(exc).__name__}: {exc}"[:2000]
        if doc:
            doc.status = "FAILED"

        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not persist worker failure for %s", document_id)


def _run_in_background(document_id: str):
    """Execute verification in a worker thread and never hide import failures."""
    db = None
    try:
        from backend.app.db.session import SessionLocal
        db = SessionLocal()

        # Import inside try: a broken service module must be logged and persisted.
        from backend.app.services.verification_service import VerificationService

        logger.info("Background verification started for %s", document_id)
        result = VerificationService.execute_verification(document_id, db)
        logger.info("Background verification finished for %s: %s", document_id, result)
    except Exception as exc:
        logger.exception("Background verification failed for %s", document_id)
        if db is not None:
            db.rollback()
            _mark_job_failed(db, document_id, exc)
    finally:
        if db is not None:
            db.close()


def dispatch_verification_job(document_id: str):
    """Dispatch document verification job based on WORKER_MODE."""
    if settings.WORKER_MODE.lower() == "celery":
        try:
            from backend.app.workers.celery_app import verify_document_task
            verify_document_task.delay(document_id)
            logger.info("Dispatched document %s to Celery queue.", document_id)
            return "celery"
        except Exception:
            logger.exception(
                "Celery enqueue failed for %s; falling back to thread worker",
                document_id,
            )

    _executor.submit(_run_in_background, document_id)
    logger.info("Dispatched document %s to in-process worker thread.", document_id)
    return "inline"
