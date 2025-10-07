#!/usr/bin/env python3
"""
PDF Batch Processor

Processes all PDF files in the input directory:
- Files smaller than MAX_CHUNK_SIZE_MB are moved directly to output directory
- Files larger than MAX_CHUNK_SIZE_MB are split into smaller chunks
- Maintains logical naming structure for output files

Usage:
  python split_pdf_by_size.py [--input-dir ./pdf_input] [--output-dir ./pdf_output] [--max-mb 5] [--compress]

Install:
  pip install pypdf
  (optional) pip install pymupdf

Configuration:
  Edit config.py to customize settings like file paths, size limits, and processing options.
"""

import argparse
import io
import os
import shutil
import logging
from pathlib import Path

from pypdf import PdfReader, PdfWriter

# Import configuration
from config import (
    PDF_INPUT_DIR, PDF_OUTPUT_DIR, MAX_CHUNK_SIZE_MB, HEADROOM_KB,
    ENABLE_COMPRESSION, OUTPUT_NAMING_PATTERN, OVERSIZED_SUFFIX,
    PROCESS_ALL_FILES, SKIP_EXISTING, CREATE_BACKUP, VERBOSE_LOGGING, LOG_FILE,
    ensure_directories_exist, get_input_files, validate_config
)

# Set up logging
def setup_logging(verbose=None):
    """Configure logging based on settings."""
    if verbose is None:
        verbose = VERBOSE_LOGGING
    log_level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_FILE) if LOG_FILE else logging.NullHandler()
        ]
    )

def approx_size_mb(b: bytes) -> float:
    """Calculate approximate size in MB from bytes."""
    return len(b) / (1024 * 1024)

def write_writer_to_bytes(writer: PdfWriter) -> bytes:
    """Convert PdfWriter to bytes."""
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()

def save_bytes(path: Path, data: bytes):
    """Save bytes to file, creating directories if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)

def get_file_size_mb(file_path: Path) -> float:
    """Get file size in MB."""
    return file_path.stat().st_size / (1024 * 1024)

def recompress_with_pymupdf(data: bytes, quality: int = 75, dpi: int = 144) -> bytes:
    """
    Re-save PDF using PyMuPDF (if available) to reduce size.
    - quality: JPEG quality for images (approx)
    - dpi: target resolution for downsampling where applicable
    """
    try:
        import fitz  # PyMuPDF
    except Exception:
        logging.warning("PyMuPDF not available, skipping compression")
        return data  # silently skip if not available

    try:
        doc = fitz.open(stream=data, filetype="pdf")
        # PyMuPDF doesn't expose a single "compress" call, but re-saving with garbage=4
        # and deflate options can help a lot. For image-heavy PDFs, use "clean" save.
        out = doc.tobytes(deflate=True, garbage=4, clean=True)
        doc.close()
        return out
    except Exception as e:
        logging.warning(f"Compression failed: {e}")
        return data

def move_file_if_small(input_path: Path, output_path: Path) -> bool:
    """
    Move file if it's smaller than max size limit.
    Returns True if file was moved (is small), False if needs splitting.
    """
    file_size_mb = get_file_size_mb(input_path)
    if file_size_mb < MAX_CHUNK_SIZE_MB:
        # File is small enough, just copy it
        shutil.copy2(input_path, output_path)
        logging.info(f"Moved small file: {input_path.name} ({file_size_mb:.2f}MB) -> {output_path.name}")
        return True
    return False

def split_pdf_by_size(input_path: Path, out_dir: Path, max_mb: float, headroom_kb: int = 64, compress: bool = False, base_name: str | None = None):
    """
    Split a PDF into multiple smaller PDFs that are each under a target size (in MB).
    - Keeps page order and page content intact.
    - Tries to pack as many pages as possible per part while respecting the size cap.
    """
    try:
        reader = PdfReader(str(input_path))
        num_pages = len(reader.pages)
        logging.info(f"Processing {input_path.name} with {num_pages} pages")

        # Prepare chunk builder
        part = 1
        writer = PdfWriter()

        # Calculate hard limit in bytes
        max_bytes = int(max_mb * 1024 * 1024)
        headroom_bytes = headroom_kb * 1024
        cap = max(0, max_bytes - headroom_bytes)

        def flush_chunk(pages_in_this_chunk: int):
            nonlocal writer, part
            if pages_in_this_chunk == 0:
                return

            raw = write_writer_to_bytes(writer)
            if compress:
                raw = recompress_with_pymupdf(raw)

            # final safety check: if still above max, fall back to single-page chunks
            if len(raw) > max_bytes and pages_in_this_chunk > 1:
                # recursively split current selection by halving until it fits
                pages = [writer.pages[i] for i in range(pages_in_this_chunk)]

                def split_pages(pages_list):
                    nonlocal part
                    if not pages_list:
                        return

                    w = PdfWriter()
                    for p in pages_list:
                        w.add_page(p)
                    data = write_writer_to_bytes(w)
                    if compress:
                        data = recompress_with_pymupdf(data)

                    if len(data) <= max_bytes:
                        out_name = OUTPUT_NAMING_PATTERN.format(
                            base_name=base_name or input_path.stem,
                            part=part
                        )
                        save_bytes(out_dir / out_name, data)
                        part += 1
                        logging.info(f"Created chunk: {out_name} ({approx_size_mb(data):.2f}MB)")
                    else:
                        if len(pages_list) == 1:
                            # cannot split further; save anyway
                            out_name = OUTPUT_NAMING_PATTERN.format(
                                base_name=f"{base_name or input_path.stem}{OVERSIZED_SUFFIX}",
                                part=part
                            )
                            save_bytes(out_dir / out_name, data)
                            part += 1
                            logging.warning(f"Created oversized chunk: {out_name} ({approx_size_mb(data):.2f}MB)")
                        else:
                            mid = len(pages_list) // 2
                            split_pages(pages_list[:mid])
                            split_pages(pages_list[mid:])

                split_pages(pages)
            else:
                out_name = OUTPUT_NAMING_PATTERN.format(
                    base_name=base_name or input_path.stem,
                    part=part
                )
                save_bytes(out_dir / out_name, raw)
                part += 1
                logging.info(f"Created chunk: {out_name} ({approx_size_mb(raw):.2f}MB)")

        pages_in_chunk = 0

        for i in range(num_pages):
            page = reader.pages[i]

            # Tentatively add page and check size
            tentative = PdfWriter()
            # copy existing pages
            for j in range(pages_in_chunk):
                tentative.add_page(writer.pages[j])
            # add new page
            tentative.add_page(page)

            data = write_writer_to_bytes(tentative)
            if compress:
                data = recompress_with_pymupdf(data)

            if len(data) <= cap or pages_in_chunk == 0:
                # Accept and continue building
                writer = tentative
                pages_in_chunk += 1
            else:
                # Flush current writer as a chunk
                flush_chunk(pages_in_chunk)
                # Start new writer with current page
                writer = PdfWriter()
                writer.add_page(page)
                pages_in_chunk = 1

        # Flush the final chunk
        flush_chunk(pages_in_chunk)

        logging.info(f"Completed processing {input_path.name}")

    except Exception as e:
        logging.error(f"Error processing {input_path.name}: {e}")
        raise

def process_single_pdf(input_path: Path, output_dir: Path, max_mb: float = MAX_CHUNK_SIZE_MB, compress: bool = ENABLE_COMPRESSION):
    """
    Process a single PDF file - move if small, split if large.
    """
    # Check if output already exists and should be skipped
    output_path = output_dir / input_path.name
    if SKIP_EXISTING and output_path.exists():
        logging.info(f"Skipping existing file: {input_path.name}")
        return

    # Check if file is small enough to just move
    if move_file_if_small(input_path, output_path):
        return

    # File is too large, need to split it
    logging.info(f"Splitting large file: {input_path.name} ({get_file_size_mb(input_path):.2f}MB)")
    split_pdf_by_size(
        input_path=input_path,
        out_dir=output_dir,
        max_mb=max_mb,
        headroom_kb=HEADROOM_KB,
        compress=compress,
        base_name=input_path.stem
    )

def process_all_pdfs(input_dir: Path = PDF_INPUT_DIR, output_dir: Path = PDF_OUTPUT_DIR,
                     max_mb: float = MAX_CHUNK_SIZE_MB, compress: bool = ENABLE_COMPRESSION):
    """
    Process all PDF files in the input directory.
    """
    if not input_dir.exists():
        logging.error(f"Input directory does not exist: {input_dir}")
        return 0

    pdf_files = list(input_dir.glob("*.pdf"))
    if not pdf_files:
        logging.warning(f"No PDF files found in {input_dir}")
        return 0

    logging.info(f"Found {len(pdf_files)} PDF files to process")

    processed_count = 0
    for pdf_file in pdf_files:
        try:
            process_single_pdf(pdf_file, output_dir, max_mb, compress)
            processed_count += 1
        except Exception as e:
            logging.error(f"Failed to process {pdf_file.name}: {e}")

    logging.info(f"Successfully processed {processed_count}/{len(pdf_files)} files")
    return processed_count

def main():
    """Main function with command-line interface."""
    ap = argparse.ArgumentParser(
        description="Batch process PDF files - move small files, split large ones",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python split_pdf_by_size.py                    # Use config.py settings
  python split_pdf_by_size.py --input-dir ./pdf_input --output-dir ./pdf_output
  python split_pdf_by_size.py --max-mb 10 --compress
  python split_pdf_by_size.py --input single_file.pdf --output-dir ./output
        """
    )

    ap.add_argument("--input-dir", type=str, help="Input directory containing PDF files")
    ap.add_argument("--output-dir", type=str, help="Output directory for processed files")
    ap.add_argument("--max-mb", type=float, help="Maximum size per chunk in MB")
    ap.add_argument("--headroom-kb", type=int, help="Safety headroom in KB")
    ap.add_argument("--compress", action="store_true", help="Enable compression using PyMuPDF")
    ap.add_argument("--no-compress", action="store_true", help="Disable compression")
    ap.add_argument("--input", "-i", type=str, help="Single input PDF file (overrides directory processing)")
    ap.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")

    args = ap.parse_args()

    # Override config with command-line arguments if provided
    input_dir = Path(args.input_dir) if args.input_dir else PDF_INPUT_DIR
    output_dir = Path(args.output_dir) if args.output_dir else PDF_OUTPUT_DIR
    max_mb = args.max_mb if args.max_mb else MAX_CHUNK_SIZE_MB
    headroom_kb = args.headroom_kb if args.headroom_kb else HEADROOM_KB
    compress = ENABLE_COMPRESSION if not args.compress and not args.no_compress else args.compress
    verbose = VERBOSE_LOGGING or args.verbose

    # Validate configuration
    validate_config()

    # Set up logging
    setup_logging(verbose)

    # Ensure directories exist
    ensure_directories_exist()

    # Process files
    if args.input:
        # Single file mode
        input_path = Path(args.input).expanduser().resolve()
        if not input_path.exists():
            logging.error(f"Input file not found: {input_path}")
            return 1

        logging.info(f"Processing single file: {input_path.name}")
        try:
            process_single_pdf(input_path, output_dir)
            logging.info("Single file processing completed")
        except Exception as e:
            logging.error(f"Failed to process single file: {e}")
            return 1
    else:
        # Batch mode
        logging.info(f"Starting batch processing from {input_dir} to {output_dir}")
        processed = process_all_pdfs(input_dir, output_dir, max_mb, compress)
        if processed > 0:
            logging.info(f"Batch processing completed successfully - {processed} files processed")
        else:
            logging.warning("No files were processed")
            return 1

    return 0

if __name__ == "__main__":
    exit(main())
