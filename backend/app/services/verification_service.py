# 2. PDF & Page Rendering
job.current_stage = "DOCUMENT_PREPROCESSING"
job.progress_percent = 15
db.commit()

logger.info(
    "Starting document preprocessing: %s, file=%s, mime=%s",
    document_id,
    local_file_path,
    doc.mime_type
)

page_images = DocumentPreprocessor.load_document_images(
    local_file_path,
    doc.mime_type
)

logger.info(
    "Document preprocessing completed: %s, pages=%d",
    document_id,
    len(page_images) if page_images else 0
)

if not page_images:
    raise ValueError("Document preprocessing failed: No pages extracted.")

doc.page_count = len(page_images)

pdf_metadata = {}

if doc.mime_type == "application/pdf":
    logger.info("Starting PDF metadata extraction: %s", document_id)

    pdf_metadata = DocumentPreprocessor.extract_pdf_metadata(
        local_file_path
    )

    logger.info("PDF metadata extraction completed: %s", document_id)

    doc.metadata_info = pdf_metadata

db.commit()
