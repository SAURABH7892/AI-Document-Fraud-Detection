"""Unit tests for cross-document field comparison."""
from types import SimpleNamespace

from backend.app.services.cross_document_intelligence import compare_documents


def make_doc(doc_id, filename, fields, status="COMPLETED"):
    return SimpleNamespace(
        id=doc_id,
        original_filename=filename,
        document_type="academic_certificate",
        status=status,
        fields=[
            SimpleNamespace(
                field_name=name,
                field_value=value,
                confidence=confidence,
            )
            for name, value, confidence in fields
        ],
    )


def test_matching_academic_fields_are_consistent():
    docs = [
        make_doc("a", "degree.pdf", [
            ("student_name", "Rahul Sharma", 0.90),
            ("roll_number", "19CS042", 0.90),
            ("issue_date", "12-05-2023", 0.90),
        ]),
        make_doc("b", "transcript.pdf", [
            ("student_name", " rahul   sharma ", 0.88),
            ("roll_number", "19CS042", 0.91),
            ("issue_date", "2023-05-12", 0.89),
        ]),
    ]
    result = compare_documents(docs)
    assert result["comparison_status"] == "CONSISTENT"
    assert result["mismatches"] == []
    assert result["academic_timeline"][0]["date"] == "2023-05-12"


def test_conflicting_roll_number_is_flagged_for_review():
    docs = [
        make_doc("a", "degree.pdf", [("roll_number", "19CS042", 0.90)]),
        make_doc("b", "marksheet.pdf", [("roll_number", "19CS043", 0.90)]),
    ]
    result = compare_documents(docs)
    assert result["comparison_status"] == "INCONSISTENT"
    assert any(item["field_name"] == "roll_number" for item in result["mismatches"])
    assert result["review_recommended"] is True


def test_missing_or_low_confidence_values_are_unavailable_not_mismatch():
    docs = [
        make_doc("a", "degree.pdf", [("student_name", "Rahul Sharma", 0.90)]),
        make_doc("b", "transcript.pdf", [("student_name", "Rahul Sharma", 0.40)]),
    ]
    result = compare_documents(docs)
    assert result["comparison_status"] == "REVIEW_REQUIRED"
    assert result["mismatches"] == []
    assert any(item["field_name"] == "student_name" for item in result["unavailable_fields"])
