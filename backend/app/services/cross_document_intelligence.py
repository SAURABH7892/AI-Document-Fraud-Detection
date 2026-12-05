"""Evidence-first comparison of extracted academic fields across owned documents."""
import re
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional


MIN_FIELD_CONFIDENCE = 0.70
COMPARABLE_FIELDS = (
    "student_name",
    "institution_name",
    "degree_course",
    "roll_number",
    "certificate_number",
    "issue_date",
    "marks_grade",
)


def normalize_value(field_name: str, value: Optional[str]) -> Optional[str]:
    """Normalize formatting without attempting semantic identity inference."""
    if value is None:
        return None
    cleaned = " ".join(str(value).strip().split())
    if not cleaned:
        return None
    if field_name == "issue_date":
        for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y"):
            try:
                return datetime.strptime(cleaned, fmt).date().isoformat()
            except ValueError:
                pass
    return re.sub(r"[^a-z0-9]", "", cleaned.casefold())


def _field_map(document: Any) -> Dict[str, Any]:
    result = {}
    for item in getattr(document, "fields", []) or []:
        # Keep the highest-confidence extraction if a field was emitted more than once.
        current = result.get(item.field_name)
        if current is None or float(item.confidence or 0) > float(current.confidence or 0):
            result[item.field_name] = item
    return result


def compare_documents(documents: Iterable[Any]) -> Dict[str, Any]:
    """Compare stored field evidence and return explicit gaps and conflicts."""
    docs = list(documents)
    field_maps = {doc.id: _field_map(doc) for doc in docs}
    comparisons: List[Dict[str, Any]] = []
    mismatches: List[Dict[str, Any]] = []
    unavailable: List[Dict[str, Any]] = []

    for field_name in COMPARABLE_FIELDS:
        values = []
        for doc in docs:
            field = field_maps[doc.id].get(field_name)
            raw_value = getattr(field, "field_value", None) if field else None
            confidence = float(getattr(field, "confidence", 0) or 0) if field else 0.0
            usable = bool(raw_value and confidence >= MIN_FIELD_CONFIDENCE)
            values.append({
                "document_id": doc.id,
                "filename": doc.original_filename,
                "value": raw_value if usable else None,
                "confidence": confidence if field else None,
                "available": usable,
                "reason": None if usable else (
                    "Field not extracted" if not raw_value else "Extraction confidence below comparison threshold"
                ),
                "_normalized": normalize_value(field_name, raw_value) if usable else None,
            })

        available_values = {v["_normalized"] for v in values if v["available"]}
        missing_count = sum(not v["available"] for v in values)
        if len(available_values) > 1:
            status = "MISMATCH"
            mismatch = {
                "field_name": field_name,
                "severity": "IDENTITY_CONFLICT" if field_name in ("student_name", "roll_number") else "FIELD_CONFLICT",
                "message": f"Different extracted {field_name.replace('_', ' ')} values were found.",
                "values": [{k: v[k] for k in ("document_id", "filename", "value", "confidence")} for v in values],
            }
            mismatches.append(mismatch)
        elif missing_count:
            status = "UNAVAILABLE"
            unavailable.append({
                "field_name": field_name,
                "documents_missing": [v["document_id"] for v in values if not v["available"]],
            })
        else:
            status = "MATCH"

        comparisons.append({
            "field_name": field_name,
            "status": status,
            "values": [{k: v[k] for k in ("document_id", "filename", "value", "confidence", "available", "reason")} for v in values],
        })

    dated_items = []
    for doc in docs:
        field = field_maps[doc.id].get("issue_date")
        if field and field.field_value and float(field.confidence or 0) >= MIN_FIELD_CONFIDENCE:
            normalized = normalize_value("issue_date", field.field_value)
            try:
                parsed = datetime.strptime(normalized, "%Y-%m-%d").date()
                dated_items.append({
                    "document_id": doc.id,
                    "filename": doc.original_filename,
                    "date": parsed.isoformat(),
                    "document_type": doc.document_type,
                })
            except (TypeError, ValueError):
                continue
    dated_items.sort(key=lambda item: item["date"])

    if mismatches:
        overall_status = "INCONSISTENT"
    elif unavailable:
        overall_status = "REVIEW_REQUIRED"
    else:
        overall_status = "CONSISTENT"

    return {
        "comparison_status": overall_status,
        "document_count": len(docs),
        "documents": [{
            "id": doc.id,
            "filename": doc.original_filename,
            "document_type": doc.document_type,
            "status": doc.status,
        } for doc in docs],
        "field_comparisons": comparisons,
        "mismatches": mismatches,
        "unavailable_fields": unavailable,
        "academic_timeline": dated_items,
        "limitations": [
            "Comparison uses previously extracted database fields; it does not independently verify a document with its issuer.",
            "Extraction confidence is a system-provided signal and is not a calibrated probability of correctness.",
            "A mismatch is a review signal, not proof of fraud. Missing or low-confidence values require manual review.",
        ],
        "review_recommended": bool(mismatches or unavailable),
    }
