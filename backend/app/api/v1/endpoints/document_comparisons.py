"""Authenticated academic cross-document comparison endpoint."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload

from backend.app.db.session import get_db
from backend.app.models.entities import AuditLog, Document, User
from backend.app.security.deps import get_current_user
from backend.app.services.cross_document_intelligence import compare_documents

router = APIRouter()


class DocumentComparisonRequest(BaseModel):
    document_ids: List[str] = Field(..., min_length=2, max_length=5)


@router.post("/compare", summary="Compare 2–5 academic documents")
def compare_academic_documents(
    payload: DocumentComparisonRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare extracted academic fields across documents owned by the caller."""
    document_ids = list(dict.fromkeys(payload.document_ids))
    if len(document_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select at least two different documents.",
        )
    if len(document_ids) > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A maximum of five documents can be compared at once.",
        )

    documents = (
        db.query(Document)
        .options(selectinload(Document.fields))
        .filter(
            Document.id.in_(document_ids),
            Document.user_id == current_user.id,
        )
        .all()
    )
    # A missing ID and a document owned by someone else both return 404.
    if len(documents) != len(document_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more documents were not found.",
        )

    not_ready = [doc.original_filename for doc in documents if doc.status != "COMPLETED"]
    if not_ready:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "All selected documents must finish analysis before comparison.",
                "documents_not_ready": not_ready,
            },
        )

    # Preserve the user's selection order rather than database query order.
    by_id = {doc.id: doc for doc in documents}
    ordered_documents = [by_id[doc_id] for doc_id in document_ids]
    result = compare_documents(ordered_documents)

    db.add(AuditLog(
        user_id=current_user.id,
        action="DOCUMENTS_COMPARED",
        resource_type="document_comparison",
        resource_id=None,
        details={
            "document_ids": document_ids,
            "comparison_status": result["comparison_status"],
            "mismatch_count": len(result["mismatches"]),
        },
    ))
    db.commit()
    return result
