
"""PDF page rendering and document image normalization."""

import os
import logging
import time
from typing import List, Dict, Any

import fitz
import cv2
import numpy as np

from PIL import Image, UnidentifiedImageError

logger = logging.getLogger(__name__)


class DocumentPreprocessor:
    """Handles PDF rendering and image normalization."""

    @staticmethod
    def render_pdf_to_images(
        pdf_path: str,
        dpi: int = 150
    ) -> List[np.ndarray]:

        if not os.path.isfile(pdf_path):
            raise FileNotFoundError(
                f"PDF file not found: {pdf_path}"
            )

        if dpi < 72 or dpi > 300:
            raise ValueError("DPI must be between 72 and 300.")

        page_images = []
        doc = None
        start_time = time.time()

        try:
            doc = fitz.open(pdf_path)

            if doc.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported.")

            total_pages = len(doc)

            if total_pages == 0:
                raise ValueError("PDF contains no pages.")

            logger.info(
                "PDF opened successfully. Total pages: %s",
                total_pages
            )

            matrix = fitz.Matrix(dpi / 72.0, dpi / 72.0)

            for page_num in range(total_pages):
                page_start = time.time()

                logger.info(
                    "Rendering page %s/%s",
                    page_num + 1,
                    total_pages
                )

                page = doc.load_page(page_num)

                pix = page.get_pixmap(
                    matrix=matrix,
                    colorspace=fitz.csRGB,
                    alpha=False
                )

                image = np.frombuffer(
                    pix.samples,
                    dtype=np.uint8
                ).reshape(
                    pix.height,
                    pix.width,
                    3
                ).copy()

                if image.size == 0:
                    raise ValueError(
                        f"Page {page_num + 1} rendered empty."
                    )

                page_images.append(image)

                logger.info(
                    "Page %s rendered in %.2f seconds",
                    page_num + 1,
                    time.time() - page_start
                )

            logger.info(
                "All %s pages rendered in %.2f seconds",
                len(page_images),
                time.time() - start_time
            )

            return page_images

        except Exception:
            logger.exception(
                "PDF rendering failed: %s",
                pdf_path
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

        if not os.path.isfile(file_path):
            raise FileNotFoundError(
                f"Document file not found: {file_path}"
            )

        if mime_type == "application/pdf":
            return DocumentPreprocessor.render_pdf_to_images(
                file_path,
                dpi=150
            )

        try:
            with Image.open(file_path) as image:
                image = image.convert("RGB")
                img = np.array(image)

            if img.size == 0:
                raise ValueError("Uploaded image is empty.")

            return [img]

        except (UnidentifiedImageError, OSError) as exc:
            logger.exception("Unable to load image: %s", file_path)
            raise ValueError(
                f"Invalid image file: {exc}"
            ) from exc

    @staticmethod
    def extract_pdf_metadata(
        pdf_path: str
    ) -> Dict[str, Any]:

        doc = None

        try:
            doc = fitz.open(pdf_path)

            metadata = {
                "page_count": len(doc),
                "producer": None,
                "creator": None,
                "creation_date": None,
                "mod_date": None,
                "is_encrypted": doc.is_encrypted,
                "has_incremental_updates": False
            }

            doc_meta = doc.metadata or {}

            metadata["producer"] = doc_meta.get("producer")
            metadata["creator"] = doc_meta.get("creator")
            metadata["creation_date"] = doc_meta.get("creationDate")
            metadata["mod_date"] = doc_meta.get("modDate")

            return metadata

        except Exception:
            logger.exception(
                "PDF metadata extraction failed: %s",
                pdf_path
            )
            raise

        finally:
            if doc is not None:
                doc.close()

    @staticmethod
    def enhance_for_ocr(
        image: np.ndarray
    ) -> np.ndarray:

        if image is None or image.size == 0:
            raise ValueError("Cannot enhance an empty image.")

        if len(image.shape) == 3:
            if image.shape[2] == 4:
                gray = cv2.cvtColor(
                    image,
                    cv2.COLOR_RGBA2GRAY
                )
            else:
                gray = cv2.cvtColor(
                    image,
                    cv2.COLOR_RGB2GRAY
                )

        elif len(image.shape) == 2:
            gray = image.copy()

        else:
            raise ValueError(
                f"Unsupported image shape: {image.shape}"
            )

        return cv2.fastNlMeansDenoising(
            gray,
            None,
            h=7
        )
