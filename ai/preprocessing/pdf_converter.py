
"""PDF page rendering and document image normalization."""

import os
import logging
from typing import List, Dict, Any

import fitz  # PyMuPDF
import cv2
import numpy as np

from PIL import Image, UnidentifiedImageError


logger = logging.getLogger(__name__)


class DocumentPreprocessor:
    """Handles PDF rendering and image normalization for OCR and forensics."""

    @staticmethod
    def render_pdf_to_images(
        pdf_path: str,
        dpi: int = 200
    ) -> List[np.ndarray]:
        """Render all PDF pages into RGB numpy arrays."""

        if not os.path.isfile(pdf_path):
            raise FileNotFoundError(
                f"PDF file not found: {pdf_path}"
            )

        if dpi < 72 or dpi > 600:
            raise ValueError("PDF rendering DPI must be between 72 and 600.")

        page_images = []
        doc = None

        try:
            doc = fitz.open(pdf_path)

            if doc.is_encrypted:
                raise ValueError(
                    "Encrypted PDFs are not supported."
                )

            if len(doc) == 0:
                raise ValueError("PDF contains no pages.")

            zoom = dpi / 72.0
            matrix = fitz.Matrix(zoom, zoom)

            for page_num in range(len(doc)):
                try:
                    page = doc.load_page(page_num)

                    pix = page.get_pixmap(
                        matrix=matrix,
                        colorspace=fitz.csRGB,
                        alpha=False,
                    )

                    image = np.frombuffer(
                        pix.samples,
                        dtype=np.uint8
                    ).reshape(
                        pix.height,
                        pix.width,
                        3,
                    ).copy()

                    if image.size == 0:
                        raise ValueError(
                            f"Page {page_num + 1} rendered empty."
                        )

                    page_images.append(image)

                except Exception as exc:
                    raise RuntimeError(
                        f"Failed to render PDF page {page_num + 1}: {exc}"
                    ) from exc

            if not page_images:
                raise ValueError(
                    "PDF rendering produced no images."
                )

            logger.info(
                "Successfully rendered %s PDF pages.",
                len(page_images),
            )

            return page_images

        except Exception:
            logger.exception(
                "PDF rendering failed for %s",
                pdf_path,
            )
            raise

        finally:
            if doc is not None:
                doc.close()

    @staticmethod
    def load_document_images(
        file_path: str,
        mime_type: str
    ) -> List[np.ndarray]:
        """Load document pages whether PDF or raster image."""

        if not os.path.isfile(file_path):
            raise FileNotFoundError(
                f"Document file not found: {file_path}"
            )

        if mime_type == "application/pdf":
            return DocumentPreprocessor.render_pdf_to_images(
                file_path
            )

        try:
            with Image.open(file_path) as image:
                image = image.convert("RGB")
                img = np.array(image)

            if img.size == 0:
                raise ValueError("Uploaded image is empty.")

            return [img]

        except (UnidentifiedImageError, OSError) as exc:
            logger.exception(
                "Unable to load uploaded image: %s",
                file_path,
            )
            raise ValueError(
                f"Invalid or unsupported image file: {exc}"
            ) from exc

    @staticmethod
    def extract_pdf_metadata(
        pdf_path: str
    ) -> Dict[str, Any]:
        """Extract PDF metadata and page count."""

        metadata = {
            "page_count": 0,
            "producer": None,
            "creator": None,
            "creation_date": None,
            "mod_date": None,
            "is_encrypted": False,
            "has_incremental_updates": False,
        }

        doc = None

        try:
            doc = fitz.open(pdf_path)

            metadata["page_count"] = len(doc)
            metadata["is_encrypted"] = doc.is_encrypted

            doc_meta = doc.metadata or {}

            metadata["producer"] = doc_meta.get("producer")
            metadata["creator"] = doc_meta.get("creator")
            metadata["creation_date"] = doc_meta.get("creationDate")
            metadata["mod_date"] = doc_meta.get("modDate")

        except Exception:
            logger.exception(
                "Failed to extract PDF metadata: %s",
                pdf_path,
            )

        finally:
            if doc is not None:
                doc.close()

        return metadata

    @staticmethod
    def enhance_for_ocr(
        image: np.ndarray
    ) -> np.ndarray:
        """Apply grayscale conversion and mild denoising."""

        if image is None or image.size == 0:
            raise ValueError(
                "Cannot enhance an empty image."
            )

        if len(image.shape) == 3:
            if image.shape[2] == 4:
                gray = cv2.cvtColor(
                    image,
                    cv2.COLOR_RGBA2GRAY,
                )
            else:
                gray = cv2.cvtColor(
                    image,
                    cv2.COLOR_RGB2GRAY,
                )
        elif len(image.shape) == 2:
            gray = image.copy()
        else:
            raise ValueError(
                f"Unsupported image shape: {image.shape}"
            )

        denoised = cv2.fastNlMeansDenoising(
            gray,
            None,
            h=7,
        )

        return denoised
