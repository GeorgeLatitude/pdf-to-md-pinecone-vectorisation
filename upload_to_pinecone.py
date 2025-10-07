#!/usr/bin/env python3
"""
Upload Markdown files to Pinecone Assistant

This script uploads all Markdown files from the pdf_to_md directory to a Pinecone assistant.
It uses configuration from config.py and loads the API key from .env file.

Usage:
  python upload_to_pinecone.py [--batch-size 10] [--assistant-name pdfchat]

Install:
  pip install --upgrade pinecone python-dotenv
"""

import argparse
import logging
import mimetypes
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone, PineconeApiException

# Import configuration
from config import (
    PDF_TO_MD_DIR,
    PINECONE_ASSISTANT_NAME,
    PINECONE_UPLOAD_BATCH_SIZE,
    PINECONE_UPLOAD_TIMEOUT,
    PINECONE_SKIP_EXISTING_UPLOADS,
    VERBOSE_LOGGING,
    validate_config,
)

# Load environment variables from .env file
load_dotenv()

def setup_logging():
    """Configure logging based on settings."""
    log_level = logging.INFO if VERBOSE_LOGGING else logging.WARNING
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )

def get_markdown_files():
    """Get Markdown files available for upload."""
    if not PDF_TO_MD_DIR.exists():
        logging.error("Markdown output directory does not exist: %s", PDF_TO_MD_DIR)
        return []

    md_files = sorted(PDF_TO_MD_DIR.glob("*.md"))
    if not md_files:
        logging.warning("No Markdown files found in %s", PDF_TO_MD_DIR)
        return []

    logging.info("Found %d Markdown files to upload", len(md_files))
    return md_files

def get_uploaded_files(assistant):
    """Return identifiers for already uploaded files."""
    try:
        entries = []
        if hasattr(assistant, "list_files"):
            entries = assistant.list_files()
        elif hasattr(assistant, "files"):
            entries = assistant.files()
        elif hasattr(assistant, "get_files"):
            entries = assistant.get_files()
        else:
            logging.warning("Assistant interface does not expose a file listing method")

        uploaded = set()
        for entry in entries:
            identifier = None
            for attr in ("file_path", "path", "name", "id"):
                if hasattr(entry, attr):
                    identifier = getattr(entry, attr)
                    break
            if identifier is None and isinstance(entry, str):
                identifier = entry
            if identifier:
                uploaded.add(identifier)

        return uploaded
    except Exception as exc:  # pragma: no cover - depends on remote API behaviour
        logging.warning("Could not retrieve uploaded files list: %s", exc)
        return set()

class UploadResult:
    __slots__ = ("success", "response", "should_stop", "status_code")

    def __init__(self, success: bool, response: object = None, should_stop: bool = False, status_code: int | None = None) -> None:
        self.success = success
        self.response = response
        self.should_stop = should_stop
        self.status_code = status_code


def upload_markdown(assistant, file_path: Path) -> UploadResult:
    """Upload a Markdown file to the Pinecone assistant with basic error handling."""
    try:
        mime, _ = mimetypes.guess_type(str(file_path))
        logging.debug("Uploading %s with detected MIME %s", file_path.name, mime or "unknown")

        response = assistant.upload_file(
            file_path=str(file_path),
            timeout=PINECONE_UPLOAD_TIMEOUT,
        )

        logging.info("Uploaded %s", file_path.name)
        return UploadResult(True, response, status_code=200)
    except PineconeApiException as exc:  # pragma: no cover - depends on network/API
        status = getattr(exc, "status", None)
        logging.error("Failed to upload %s: %s", file_path.name, exc)
        if status == 403 and "quota" in exc.body.lower():
            logging.error(
                "File quota reached (status 403). Stopping further uploads to avoid extra failures."
            )
            return UploadResult(False, exc, should_stop=True, status_code=status)
        if status == 429:
            logging.warning(
                "Pinecone returned 429 (Too Many Requests). Will retry with backoff: %s",
                file_path.name,
            )
            return UploadResult(False, exc, status_code=status)
        return UploadResult(False, exc, status_code=status)
    except Exception as exc:  # pragma: no cover - depends on network/API
        logging.error("Failed to upload %s: %s", file_path.name, exc)
        return UploadResult(False, exc)

def upload_in_batches(assistant, file_paths, batch_size=PINECONE_UPLOAD_BATCH_SIZE):
    """Upload Markdown files in batches while respecting rate limits."""
    total_files = len(file_paths)
    uploaded = 0
    failed = 0
    consecutive_rate_limits = 0

    for index in range(0, total_files, batch_size):
        batch = file_paths[index : index + batch_size]
        logging.info(
            "Uploading batch %d/%d (%d files)",
            (index // batch_size) + 1,
            (total_files + batch_size - 1) // batch_size,
            len(batch),
        )

        for file_path in batch:
            result = upload_markdown(assistant, file_path)
            if result.success:
                uploaded += 1
                consecutive_rate_limits = 0
            else:
                failed += 1
                if result.should_stop:
                    logging.error("Stopping uploads early due to quota limits.")
                    return uploaded, failed
                if result.status_code == 429:
                    consecutive_rate_limits += 1
                    backoff = min(10, 1 + consecutive_rate_limits)
                    logging.info("Backing off for %s seconds before next upload attempt", backoff)
                    time.sleep(backoff)
                    continue

                consecutive_rate_limits = 0

            time.sleep(0.5)

        if index + batch_size < total_files:
            time.sleep(2)

    return uploaded, failed

def main():
    """Main function to upload Markdown files to Pinecone."""
    ap = argparse.ArgumentParser(
        description="Upload Markdown files from pdf_to_md to a Pinecone assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python upload_to_pinecone.py                    # Use config.py settings
  python upload_to_pinecone.py --batch-size 5     # Upload in smaller batches
  python upload_to_pinecone.py --assistant-name myassistant
        """,
    )

    ap.add_argument("--batch-size", type=int, help="Number of files to upload per batch")
    ap.add_argument("--assistant-name", type=str, help="Name of the Pinecone assistant")
    ap.add_argument("--timeout", type=int, help="Upload timeout in seconds (None for no timeout)")
    ap.add_argument("--skip-existing", action="store_true", help="Skip files that may already be uploaded")
    ap.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")

    args = ap.parse_args()

    # Override config with command-line arguments if provided
    batch_size = args.batch_size if args.batch_size else PINECONE_UPLOAD_BATCH_SIZE
    assistant_name = args.assistant_name if args.assistant_name else PINECONE_ASSISTANT_NAME
    timeout = args.timeout if args.timeout is not None else PINECONE_UPLOAD_TIMEOUT
    skip_existing = PINECONE_SKIP_EXISTING_UPLOADS or args.skip_existing
    verbose = VERBOSE_LOGGING or args.verbose

    # Update global logging setting
    import sys
    sys.modules[__name__].VERBOSE_LOGGING = verbose

    # Validate configuration
    validate_config()

    # Set up logging
    setup_logging()

    # Get API key from environment
    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        logging.error("PINECONE_API_KEY not found in .env file")
        return 1

    # Initialize Pinecone
    try:
        pc = Pinecone(api_key=api_key)
        logging.info("Connected to Pinecone successfully")
    except Exception as e:
        logging.error(f"Failed to connect to Pinecone: {e}")
        return 1

    # Create or connect to assistant
    try:
        # Try to connect to existing assistant first
        try:
            assistant = pc.assistant.Assistant(assistant_name=assistant_name)
            logging.info(f"Connected to existing assistant: {assistant_name}")
        except Exception:
            # If assistant doesn't exist, create it
            logging.info(f"Creating new assistant: {assistant_name}")
            assistant = pc.assistant.create_assistant(
                assistant_name=assistant_name,
                metadata={"description": "PDF document assistant"}
            )
            logging.info(f"Created assistant: {assistant_name}")
    except Exception as e:
        logging.error(f"Failed to connect/create assistant '{assistant_name}': {e}")
        return 1

    # Get files to upload
    md_files = get_markdown_files()
    if not md_files:
        logging.error("No files to upload")
        return 1

    # Filter out already uploaded files if requested
    if skip_existing:
        uploaded_files = get_uploaded_files(assistant)
        original_count = len(md_files)
        if uploaded_files:
            md_files = [f for f in md_files if str(f) not in uploaded_files]
            logging.info(
                "Filtered out %d already uploaded files",
                original_count - len(md_files),
            )

    # Upload files in batches
    logging.info(
        "Starting upload of %d files in batches of %d",
        len(md_files),
        batch_size,
    )
    uploaded_count, failed_count = upload_in_batches(assistant, md_files, batch_size)

    # Final summary
    logging.info("Upload completed: %d successful, %d failed", uploaded_count, failed_count)

    if failed_count > 0:
        logging.warning(f"{failed_count} files failed to upload")
        return 1

    logging.info("All files uploaded successfully!")
    return 0

if __name__ == "__main__":
    exit(main())
