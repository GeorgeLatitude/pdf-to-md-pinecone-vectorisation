"""
Configuration file for PDF processing script.

This file contains all configurable settings for the PDF splitting and processing operations.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

try:
    # Use the current (>=1.0) SDK entry point which exposes OCR through the dynamic client.
    from mistralai import Mistral
except ModuleNotFoundError as exc:  # pragma: no cover - import side effect only fires at runtime
    raise ModuleNotFoundError(
        "Dependency 'mistralai' is not available. Install it in the same environment as the "
        "Python interpreter that runs the scripts, for example with 'python -m pip install "
        "mistralai'."
    ) from exc

# Load environment from .env (expects MISTRAL_API_KEY)
load_dotenv()

#########################split_pdf_by_size.py script settings#########################
BASE_DIR = Path(__file__).resolve().parent
PDF_INPUT_DIR = BASE_DIR / "pdf_input"
PDF_OUTPUT_DIR = BASE_DIR / "pdf_output"


# File size limits (in MB)
MAX_CHUNK_SIZE_MB = 10.0

# Processing options
HEADROOM_KB = 64  # Safety headroom to avoid going over size limit
ENABLE_COMPRESSION = False  # Whether to use PyMuPDF compression (requires pymupdf package)

# Naming options
OUTPUT_NAMING_PATTERN = "{base_name}_part{part:03d}.pdf"  # Pattern for split files
OVERSIZED_SUFFIX = "_oversized"  # Suffix for files that couldn't be split further

# Processing behavior
PROCESS_ALL_FILES = True  # Process all PDFs in input directory
SKIP_EXISTING = True  # Skip files that already exist in output directory
CREATE_BACKUP = False  # Create backup of original files before processing

# Logging options
VERBOSE_LOGGING = True  # Enable detailed logging
LOG_FILE = None  # Log to file instead of console (None = console only)

#########################ocr_pdf.py script settings#########################
PDF_TO_MD_DIR = BASE_DIR / "pdf_to_md"
# Ensure output directories exist
PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PDF_TO_MD_DIR.mkdir(parents=True, exist_ok=True)

# --- Mistral client ---
# Using official Mistral client & OCR model per docs:
# client.ocr.process(model="mistral-ocr-latest", document={...}, include_image_base64=True)
# https://docs.mistral.ai/capabilities/document_ai/basic_ocr/
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
if not MISTRAL_API_KEY:
    raise RuntimeError(
        "Missing MISTRAL_API_KEY. Add it to your .env, e.g. MISTRAL_API_KEY=sk-..."
    )

MISTRAL_MODEL = "mistral-ocr-latest"
mistral_client = Mistral(api_key=MISTRAL_API_KEY)


#########################upload_to_pinecone.py script settings#########################
PINECONE_ASSISTANT_NAME = "pdfchat"  # Name of the Pinecone assistant
PINECONE_UPLOAD_BATCH_SIZE = 10  # Number of files to upload in each batch
PINECONE_UPLOAD_TIMEOUT = None  # Timeout for upload operations (None = no timeout)
PINECONE_SKIP_EXISTING_UPLOADS = True  # Skip files that are already uploaded

def ensure_directories_exist():
    """Ensure input and output directories exist."""
    PDF_INPUT_DIR.mkdir(exist_ok=True)
    PDF_OUTPUT_DIR.mkdir(exist_ok=True)
    PDF_TO_MD_DIR.mkdir(exist_ok=True)

def get_input_files():
    """Get list of PDF files to process."""
    if not PDF_INPUT_DIR.exists():
        return []

    return list(PDF_INPUT_DIR.glob("*.pdf"))

def validate_config():
    """Validate configuration settings."""
    if MAX_CHUNK_SIZE_MB <= 0:
        raise ValueError("MAX_CHUNK_SIZE_MB must be positive")

    if HEADROOM_KB < 0:
        raise ValueError("HEADROOM_KB must be non-negative")

    if not PDF_INPUT_DIR:
        raise ValueError("PDF_INPUT_DIR cannot be empty")

    if not PDF_OUTPUT_DIR:
        raise ValueError("PDF_OUTPUT_DIR cannot be empty")

    if not PDF_TO_MD_DIR:
        raise ValueError("PDF_TO_MD_DIR cannot be empty")
