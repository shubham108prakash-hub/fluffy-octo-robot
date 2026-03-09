# Imports
import io
import logging
import requests
import easyocr
from pathlib import Path
import pdfplumber
import fitz
from PIL import Image

# Logger Setup
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("pdf_extractor")

# Initialize EasyOCR 
logger.info("Initializing EasyOCR reader for English...")
try:
    reader = easyocr.Reader(['en'])
    logger.info("EasyOCR reader initialized successfully.")
except Exception as e:
    logger.critical(f"Failed to initialize EasyOCR reader: {e}", exc_info=True)
    raise


def _ocr_images(images: list) -> str:
    """OCR each page image and combine text."""
    logger.debug(f"Starting OCR on {len(images)} page image(s)...")
    all_text = []

    for i, img in enumerate(images, start=1):
        try:
            logger.debug(f"Processing page {i}/{len(images)}...")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            result = reader.readtext(buf.getvalue())
            page_text = " ".join([text for _, text, _ in result])

            if page_text.strip():
                logger.debug(f"Page {i}: extracted {len(page_text)} characters.")
                all_text.append(page_text.strip())
            else:
                logger.warning(f"Page {i}: no text found after OCR.")
        except Exception as e:
            logger.error(f"OCR failed on page {i}: {e}", exc_info=True)

    combined = "\n".join(all_text).strip()
    logger.info(f"OCR complete. Total characters extracted: {len(combined)}")
    return combined


def extract_text_from_url(file_url: str) -> str:
    logger.info(f"Received file URL: {file_url}")

    ext = Path(file_url.split("?")[0]).suffix.lower()
    logger.debug(f"Detected file extension: '{ext}'")

    if ext != ".pdf":
        logger.warning(f"Unsupported file type: '{ext}'. Only PDF is supported.")
        return f"File type '{ext}' is not supported."

    # Download File 
    try:
        logger.debug("Downloading file from URL...")
        response = requests.get(file_url)
        response.raise_for_status()
        file_bytes = response.content
        logger.info(f"File downloaded successfully. Size: {len(file_bytes)} bytes")
    except requests.RequestException as e:
        logger.error(f"Failed to download file from {file_url}: {e}", exc_info=True)
        raise

    # Step 1: Native PDF Extraction 
    logger.info("Attempting native PDF text extraction with pdfplumber...")
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            logger.debug(f"PDF has {len(pdf.pages)} page(s).")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)

        if text.strip():
            logger.info(f"Native extraction successful. Characters extracted: {len(text.strip())}")
            return text.strip()
        else:
            logger.warning("Native extraction returned empty text. Falling back to OCR...")
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}", exc_info=True)

    # Step 2: OCR Fallback via PyMuPDF
    logger.info("Attempting OCR fallback using PyMuPDF + EasyOCR...")
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        logger.debug(f"PyMuPDF opened PDF with {len(doc)} page(s).")

        images = []
        for page_num, page in enumerate(doc, start=1):
            logger.debug(f"Rendering page {page_num} to image at 200 DPI...")
            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)

        logger.info(f"Rendered {len(images)} page(s). Starting OCR...")
        text = _ocr_images(images)

        if text.strip():
            logger.info(f"OCR fallback successful. Characters extracted: {len(text.strip())}")
            return text.strip()
        else:
            logger.warning("OCR fallback also returned empty text.")
    except Exception as e:
        logger.error(f"PyMuPDF + OCR fallback failed: {e}", exc_info=True)

    logger.critical("All extraction methods failed. No text could be extracted.")
    return "No text could be extracted from this PDF file."


def extract_text_from_file(file_path: str) -> str:
    logger.info(f"Received file path: {file_path}")

    ext = Path(file_path).suffix.lower()
    logger.debug(f"Detected file extension: '{ext}'")

    if ext != ".pdf":
        logger.warning(f"Unsupported file type: '{ext}'. Only PDF is supported.")
        return f"File type '{ext}' is not supported."

    # Read File
    try:
        logger.debug("Reading file from local path...")
        file_bytes = Path(file_path).read_bytes()
        logger.info(f"File read successfully. Size: {len(file_bytes)} bytes")
    except IOError as e:
        logger.error(f"Failed to read file from {file_path}: {e}", exc_info=True)
        raise

    # Step 1: Native PDF Extraction
    logger.info("Attempting native PDF text extraction with pdfplumber...")
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            logger.debug(f"PDF has {len(pdf.pages)} page(s).")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)

        if text.strip():
            logger.info(f"Native extraction successful. Characters extracted: {len(text.strip())}")
            return text.strip()
        else:
            logger.warning("Native extraction returned empty text. Falling back to OCR...")
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}", exc_info=True)

    # Step 2: OCR Fallback via PyMuPDF
    logger.info("Attempting OCR fallback using PyMuPDF + EasyOCR...")
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        logger.debug(f"PyMuPDF opened PDF with {len(doc)} page(s).")

        images = []
        for page_num, page in enumerate(doc, start=1):
            logger.debug(f"Rendering page {page_num} to image at 200 DPI...")
            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)

        logger.info(f"Rendered {len(images)} page(s). Starting OCR...")
        text = _ocr_images(images)

        if text.strip():
            logger.info(f"OCR fallback successful. Characters extracted: {len(text.strip())}")
            return text.strip()
        else:
            logger.warning("OCR fallback also returned empty text.")
    except Exception as e:
        logger.error(f"PyMuPDF + OCR fallback failed: {e}", exc_info=True)

    logger.critical("All extraction methods failed. No text could be extracted.")
    return "No text could be extracted from this PDF file."



def extract_text_from_bytes(file_buf: io.BytesIO) -> str:
    file_bytes = file_buf.getvalue()
    logger.info(f"Processing PDF from bytes. Size: {len(file_bytes)} bytes")

    # Step 1: Native PDF Extraction
    logger.info("Attempting native PDF text extraction with pdfplumber...")
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            logger.debug(f"PDF has {len(pdf.pages)} page(s).")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        if text.strip():
            logger.info(f"Native extraction successful. Characters extracted: {len(text.strip())}")
            return text.strip()
        else:
            logger.warning("Native extraction returned empty text. Falling back to OCR...")
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}", exc_info=True)

    # Step 2: OCR Fallback via PyMuPDF
    logger.info("Attempting OCR fallback using PyMuPDF + EasyOCR...")
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        images = []
        for page_num, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            images.append(img)
        text = _ocr_images(images)
        if text.strip():
            return text.strip()
    except Exception as e:
        logger.error(f"PyMuPDF + OCR fallback failed: {e}", exc_info=True)

    return "No text could be extracted from this PDF file."