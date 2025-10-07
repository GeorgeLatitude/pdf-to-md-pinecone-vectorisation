# PDF Processing Pipeline

A comprehensive solution for processing PDF documents with OCR enhancement and uploading them to Pinecone for AI-powered document search and analysis.

## 🚀 Overview

This project provides three main functionalities:

pdf_input/ (PDFs) 
    ↓ [split_pdf_by_size.py]
pdf_output/ (PDFs <5MB) 
    ↓ [ocr_pdf.py] 
pdf_to_md/ (Markdown files) 
    ↓ [upload_to_pinecone.py]
Pinecone (Vectorized markdown content)

## ✨ Features

### Complete Pipeline (`main.py`)
- **Orchestrated Workflow**: Runs splitting → OCR → upload in sequence
- **Step Control**: Skip individual steps or run complete pipeline
- **Error Recovery**: Continues processing even if individual steps fail
- **Comprehensive Logging**: Detailed progress tracking across all steps
- **Prerequisites Checking**: Validates dependencies and API keys before starting

### PDF Splitting (`split_pdf_by_size.py`)
- **Batch Processing**: Processes all PDF files in the `pdf_input/` directory
- **Size-Based Logic**: Files < 1MB are moved directly, files > 1MB are split into smaller chunks
- **Smart Splitting**: Intelligently packs pages to maximize chunk size while staying under limits
- **Compression Support**: Optional PyMuPDF compression for smaller file sizes
- **Configurable Settings**: All parameters configurable via `config.py`

### OCR Enhancement (`ocr_pdf.py`)
- **Mistral OCR Integration**: Uses Mistral's OCR API for high-quality text extraction
- **PDF to Markdown Conversion**: Converts PDFs directly to structured Markdown format
- **Batch Processing**: Processes all PDF files in the `pdf_output/` directory
- **Smart Processing**: Preserves source file references and page structure in output
- **API-Based OCR**: Leverages Mistral's `mistral-ocr-latest` model for accurate text recognition
- **Error Handling**: Robust retry logic for API failures and transient errors

### Pinecone Upload (`upload_to_pinecone.py`)
- **Batch Upload**: Uploads files in configurable batches to avoid API limits
- **Error Handling**: Gracefully handles upload failures and continues processing
- **Progress Tracking**: Detailed logging shows upload progress and results
- **Environment Integration**: Uses `.env` file for API key management

## 📋 Requirements

### Core Dependencies
```bash
pip install -r requirements.txt
```

### Optional Dependencies
```bash
pip install pymupdf                 # PDF compression (optional)
```

## ⚙️ Configuration

### Configuration File (`config.py`)

#### PDF Splitting Settings
```python
# Directory paths
PDF_INPUT_DIR = Path("pdf_input")      # Source PDF files
PDF_OUTPUT_DIR = Path("pdf_output")    # Processed PDF files

# File size limits (in MB)
MAX_CHUNK_SIZE_MB = 1.0               # Maximum size per chunk

# Processing options
HEADROOM_KB = 64                      # Safety buffer for size calculations
ENABLE_COMPRESSION = False            # Enable PyMuPDF compression
```

#### OCR Settings (Mistral)
```python
# Mistral OCR configuration
MISTRAL_MODEL = "mistral-ocr-latest"    # Mistral OCR model to use
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")  # API key from .env file

# Processing options
INCLUDE_IMAGE_BASE64 = False            # Include base64 images in OCR response
RETRY_ATTEMPTS = 3                      # Number of retry attempts for API calls
RETRY_BACKOFF_SEC = 2.0                 # Backoff time between retries

# Output formatting
PDF_TO_MD_DIR = Path("pdf_to_md")       # Directory for markdown outputs
```

#### Pinecone Settings
```python
# Pinecone configuration
PINECONE_ASSISTANT_NAME = "pdfchat"           # Assistant name
PINECONE_UPLOAD_BATCH_SIZE = 10              # Files per batch
PINECONE_UPLOAD_TIMEOUT = None               # Upload timeout
PINECONE_SKIP_EXISTING_UPLOADS = True        # Skip already uploaded files
```

#### Logging & Behavior
```python
VERBOSE_LOGGING = True               # Detailed logging
PROCESS_ALL_FILES = True            # Process all PDFs in directory
SKIP_EXISTING = True               # Skip already processed files
```

## 🔧 Setup

### 1. Environment Variables
Create a `.env` file in the project root:
```bash
PINECONE_API_KEY=your_pinecone_api_key_here
MISTRAL_API_KEY=your_mistral_api_key_here
```

### 2. Directory Structure
```
PDF_cut_up/
├── pdf_input/          # Place your PDF files here
├── pdf_output/         # Processed PDFs will be saved here
├── config.py          # Configuration settings
├── main.py            # Complete pipeline orchestrator
├── split_pdf_by_size.py   # PDF splitting script
├── ocr_pdf.py         # OCR enhancement script
├── upload_to_pinecone.py  # Pinecone upload script
├── .env               # API keys (create this file)
└── README.md          # This file
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
# The requirements.txt includes all necessary dependencies including Mistral AI SDK
```

## 🎯 Usage

### Complete Pipeline (Recommended)

#### Run Complete Pipeline
```bash
# Run the entire workflow: split → OCR → upload
python main.py

# Verbose logging
python main.py --verbose

# Dry run (see what would happen without executing)
python main.py --dry-run
```

#### Skip Specific Steps
```bash
# Only run splitting and OCR (skip upload)
python main.py --skip-upload

# Only run OCR (skip splitting and upload)
python main.py --skip-split --skip-upload

# Only run upload (skip splitting and OCR)
python main.py --skip-split --skip-ocr
```

#### Custom Configuration
```bash
# Use different OCR language
python main.py --lang eng+nld

# Force OCR even on text-based PDFs
python main.py --force-ocr

# Set custom chunk size for splitting
python main.py --max-mb 2.0

# Enable compression
python main.py --compress

# Custom assistant name
python main.py --assistant-name mydocuments
```

### Individual Scripts

#### PDF Splitting

#### Basic Usage (uses config.py settings)
```bash
python split_pdf_by_size.py
```

#### Command Line Options
```bash
# Process specific directory
python split_pdf_by_size.py --input-dir ./my_pdfs --output-dir ./processed

# Override size limits
python split_pdf_by_size.py --max-mb 2.5 --headroom-kb 128

# Enable compression
python split_pdf_by_size.py --compress

# Process single file
python split_pdf_by_size.py --input large_file.pdf --output-dir ./output

# Verbose logging
python split_pdf_by_size.py --verbose
```

#### OCR Processing

##### Basic Usage (process pdf_output directory)
```bash
python ocr_pdf.py
```

##### Command Line Options
```bash
# The OCR script processes all PDFs in pdf_output/ and converts them to Markdown
# No command line options are currently implemented for the Mistral OCR version
# All configuration is handled through config.py

# Verbose logging (if implemented)
python ocr_pdf.py --verbose
```

### Pinecone Upload

#### Basic Usage (uses config.py settings)
```bash
python upload_to_pinecone.py
```

#### Command Line Options
```bash
# Custom batch size
python upload_to_pinecone.py --batch-size 5

# Different assistant name
python upload_to_pinecone.py --assistant-name mydocuments

# Custom timeout
python upload_to_pinecone.py --timeout 300

# Skip existing uploads check
python upload_to_pinecone.py --skip-existing

# Verbose logging
python upload_to_pinecone.py --verbose
```

## 📊 Workflow

### Complete Pipeline (Recommended)
```bash
# Run the entire pipeline in one command
python main.py

# Or run individual steps if needed:
# 1. Split large PDF files into manageable chunks
python split_pdf_by_size.py

# 2. Add OCR text layers to image-based PDFs
python ocr_pdf.py

# 3. Upload all processed PDFs to Pinecone
python upload_to_pinecone.py
```

### Expected Results
- **Input**: PDF files in `pdf_input/` (any format supported by Mistral OCR)
- **Step 1**: Files split into <10MB chunks in `pdf_output/` (structure preserved)
- **Step 2**: All PDFs converted to Markdown format in `pdf_to_md/` using Mistral OCR
- **Step 3**: All Markdown files uploaded to Pinecone Assistant with searchable content
- **Output**: AI-ready document collection in Pinecone with full text search capability

## 🔍 Monitoring & Troubleshooting

### Logging
- Enable verbose logging with `--verbose` flag
- Check console output for progress and error messages
- Failed uploads are logged with specific error details

### Common Issues

#### PDF Splitting Issues
- **"File too large"**: Increase `MAX_CHUNK_SIZE_MB` in config.py
- **"Compression failed"**: Install PyMuPDF or disable compression
- **"No space left"**: Check available disk space in output directory

#### OCR Processing Issues (Mistral)
- **"Missing MISTRAL_API_KEY"**: Add `MISTRAL_API_KEY=your_key` to your `.env` file
- **"Mistral API error"**: Check your API key validity and account limits
- **"Rate limited"**: Mistral has API rate limits - the script includes retry logic
- **"OCR failed"**: Verify the PDF is not corrupted and is under API size limits
- **"No markdown output"**: Check Mistral API response and network connectivity

#### Pinecone Upload Issues
- **"Authentication failed"**: Verify `PINECONE_API_KEY` in `.env` file
- **"Rate limited"**: Reduce `PINECONE_UPLOAD_BATCH_SIZE`
- **"Assistant not found"**: Check `PINECONE_ASSISTANT_NAME` or let script create new one

### File Size Management
- Monitor `pdf_output/` directory size (includes OCR-enhanced files)
- Adjust `MAX_CHUNK_SIZE_MB` based on your needs
- Consider enabling compression for smaller file sizes
- OCR processing may increase file sizes due to added text layers
- Use `--no-backup` with OCR if disk space is limited

## 📈 Performance Tips

### For Large Collections
- Start with smaller batch sizes (5-10 files)
- Enable compression to reduce file sizes
- Use verbose logging to monitor progress
- Consider processing in stages if dealing with thousands of files
- OCR processing can be time-intensive - plan accordingly

### OCR Processing Optimization (Mistral)
- Mistral OCR processes files sequentially (no parallel processing option)
- API rate limits apply - monitor your usage in Mistral dashboard
- Large files (>50MB) may fail - ensure proper PDF splitting first
- Consider processing in smaller batches if you encounter API limits

### API Rate Limits
- Pinecone may have rate limits - respect them with appropriate delays
- Monitor upload success rates and adjust batch sizes accordingly
- The script includes built-in delays between batches
