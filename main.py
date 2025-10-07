#!/usr/bin/env python3
"""
PDF Processing Pipeline

This script orchestrates the complete PDF processing pipeline:
1. Split large PDF files into smaller chunks (split_pdf_by_size)
2. Run OCR with Mistral and emit Markdown (ocr_pdf)
3. Upload processed Markdown files to Pinecone (upload_to_pinecone)

Usage:
  python main.py [--skip-split] [--skip-ocr] [--skip-upload] [--verbose]

Install:
  pip install pypdf ocrmypdf python-dotenv pinecone
"""
import argparse
import logging
import subprocess
import sys
from pathlib import Path
from typing import List

# Import configuration
from config import (
    PDF_INPUT_DIR,
    PDF_OUTPUT_DIR,
    PDF_TO_MD_DIR,
    VERBOSE_LOGGING,
    MAX_CHUNK_SIZE_MB,
    ENABLE_COMPRESSION,
    PINECONE_ASSISTANT_NAME,
    PINECONE_UPLOAD_BATCH_SIZE,
    MISTRAL_MODEL,
)


def setup_logging(verbose: bool = None):
    """Configure logging for the pipeline."""
    if verbose is None:
        verbose = VERBOSE_LOGGING

    log_level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
    )


def run_script(script_path: Path, args: List[str] = None) -> bool:
    """
    Run a Python script with optional arguments.
    Returns True if successful, False otherwise.
    """
    if args is None:
        args = []

    cmd = [sys.executable, str(script_path)] + args

    try:
        logging.info(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)

        if result.stdout:
            logging.info(f"Output: {result.stdout.strip()}")
        if result.stderr:
            logging.warning(f"Warnings: {result.stderr.strip()}")

        return True

    except subprocess.CalledProcessError as e:
        logging.error(f"Script {script_path.name} failed with exit code {e.returncode}")
        if e.stdout:
            logging.error(f"Stdout: {e.stdout.strip()}")
        if e.stderr:
            logging.error(f"Stderr: {e.stderr.strip()}")
        return False
    except FileNotFoundError:
        logging.error(f"Script not found: {script_path}")
        return False
    except Exception as e:
        logging.error(f"Unexpected error running {script_path}: {e}")
        return False


def step_split_pdfs(input_dir: Path, output_dir: Path, max_mb: float, compress: bool, verbose: bool) -> bool:
    """Step 1: Split large PDF files into smaller chunks."""
    logging.info("=" * 60)
    logging.info("STEP 1: Splitting PDF files")
    logging.info("=" * 60)

    split_script = Path(__file__).parent / "split_pdf_by_size.py"

    args = [
        "--input-dir",
        str(input_dir),
        "--output-dir",
        str(output_dir),
        "--max-mb",
        str(max_mb),
    ]

    if compress:
        args.append("--compress")

    return run_script(split_script, args)


def step_ocr_pdfs(output_dir: Path, verbose: bool) -> bool:
    """Step 2: Convert PDFs to Markdown using Mistral OCR."""
    logging.info("=" * 60)
    logging.info("STEP 2: Converting PDFs to Markdown")
    logging.info("=" * 60)

    ocr_script = Path(__file__).parent / "ocr_pdf.py"

    args = ["--verbose"] if verbose else []

    return run_script(ocr_script, args)


def step_upload_pdfs(md_dir: Path, assistant_name: str, batch_size: int, verbose: bool) -> bool:
    """Step 3: Upload Markdown files to Pinecone."""
    logging.info("=" * 60)
    logging.info("STEP 3: Uploading to Pinecone")
    logging.info("=" * 60)

    upload_script = Path(__file__).parent / "upload_to_pinecone.py"

    args = [
        "--assistant-name",
        assistant_name,
        "--batch-size",
        str(batch_size),
    ]
    if verbose:
        args.append("--verbose")

    return run_script(upload_script, args)


def check_prerequisites() -> bool:
    """Check if all required dependencies are installed."""
    logging.info("Checking prerequisites...")

    missing_deps = []

    # Check for required packages
    try:
        import pypdf
    except ImportError:
        missing_deps.append("pypdf")

    try:
        import ocrmypdf
    except ImportError:
        missing_deps.append("ocrmypdf")

    try:
        import pinecone
    except ImportError:
        missing_deps.append("pinecone")

    try:
        import dotenv
    except ImportError:
        missing_deps.append("python-dotenv")

    if missing_deps:
        logging.error("Missing required dependencies:")
        for dep in missing_deps:
            logging.error(f"  - {dep}")
        logging.error("Install with: pip install pypdf ocrmypdf pinecone python-dotenv")
        return False

    # Check for API key
    import os
    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        logging.error("PINECONE_API_KEY not found in .env file")
        logging.error("Please create a .env file with your Pinecone API key")
        return False

    logging.info("All prerequisites satisfied")
    return True


def main():
    """Main pipeline function."""
    ap = argparse.ArgumentParser(
        description="PDF Processing Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Run complete pipeline
  python main.py --skip-split             # Skip splitting, start with OCR
  python main.py --skip-ocr --skip-upload # Only run splitting
  python main.py --lang nld+eng           # Use Dutch+English OCR
  python main.py --max-mb 2.0             # Set max chunk size to 2MB
  python main.py --verbose                # Enable verbose logging
        """
    )

    # Pipeline control
    ap.add_argument("--skip-split", action="store_true", help="Skip PDF splitting step")
    ap.add_argument("--skip-ocr", action="store_true", help="Skip OCR processing step")
    ap.add_argument("--skip-upload", action="store_true", help="Skip Pinecone upload step")

    # Configuration overrides
    ap.add_argument("--input-dir", type=str, help="Input directory (default: pdf_input)")
    ap.add_argument("--output-dir", type=str, help="Output directory (default: pdf_output)")
    ap.add_argument("--max-mb", type=float, help="Maximum chunk size in MB")
    ap.add_argument("--compress", action="store_true", help="Enable PDF compression")
    ap.add_argument("--no-compress", action="store_true", help="Disable PDF compression")
    ap.add_argument("--skip-existing-ocr", action="store_true", help="Skip OCR for existing files")
    ap.add_argument("--assistant-name", type=str, help="Pinecone assistant name")
    ap.add_argument("--batch-size", type=int, help="Upload batch size")

    # Other options
    ap.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    ap.add_argument("--dry-run", action="store_true", help="Show what would be done without executing")

    args = ap.parse_args()

    # Set up logging
    setup_logging(args.verbose)

    # Check prerequisites
    if not check_prerequisites():
        return 1

    # Set up directories
    input_dir = Path(args.input_dir) if args.input_dir else PDF_INPUT_DIR
    output_dir = Path(args.output_dir) if args.output_dir else PDF_OUTPUT_DIR

    # Set up configuration
    max_mb = args.max_mb if args.max_mb is not None else MAX_CHUNK_SIZE_MB
    compress = args.compress if args.compress or args.no_compress else ENABLE_COMPRESSION
    if args.no_compress:
        compress = False

    # Pinecone settings - use defaults from config if not specified
    assistant_name = args.assistant_name or PINECONE_ASSISTANT_NAME
    batch_size = args.batch_size or PINECONE_UPLOAD_BATCH_SIZE

    logging.info("PDF Processing Pipeline")
    logging.info("=" * 60)
    logging.info(f"Input directory:  {input_dir}")
    logging.info(f"Output directory: {output_dir}")
    logging.info(f"Markdown dir:     {PDF_TO_MD_DIR}")
    logging.info(f"Max chunk size:   {max_mb}MB")
    logging.info(f"Compression:      {compress}")
    logging.info(f"Assistant name:   {assistant_name}")
    logging.info(f"Batch size:       {batch_size}")
    logging.info("")

    if args.dry_run:
        logging.info("DRY RUN - No actual processing will be performed")
        return 0

    # Execute pipeline steps
    success = True

    if not args.skip_split:
        if not step_split_pdfs(input_dir, output_dir, max_mb, compress, args.verbose):
            success = False
            logging.error("Pipeline failed at PDF splitting step")

    if success and not args.skip_ocr:
        if not step_ocr_pdfs(output_dir, args.verbose):
            success = False
            logging.error("Pipeline failed at OCR processing step")

    if success and not args.skip_upload:
        if not step_upload_pdfs(PDF_TO_MD_DIR, assistant_name, batch_size, args.verbose):
            success = False
            logging.error("Pipeline failed at upload step")

    # Final status
    logging.info("=" * 60)
    if success:
        logging.info("PIPELINE COMPLETED SUCCESSFULLY")
        logging.info("All PDF files have been processed into Markdown and uploaded to Pinecone")
        return 0
    else:
        logging.error("PIPELINE FAILED")
        logging.error("Check the logs above for specific error details")
        return 1


if __name__ == "__main__":
    exit(main())
