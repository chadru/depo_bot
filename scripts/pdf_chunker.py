#!/usr/bin/env python3
"""
PDF Chunker for Deposition Analysis Bot

Splits deposition PDFs into manageable chunks (~4000 tokens) while preserving
page numbers and line references for accurate citations.

Requirements:
    pip install pdfplumber tiktoken

Usage:
    python pdf_chunker.py <pdf_file> [--output-dir OUTPUT_DIR] [--chunk-size TOKENS]

Example:
    python pdf_chunker.py ../input/smith_deposition.pdf --chunk-size 4000
"""

import argparse
import os
import re
import sys
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    print("Error: pdfplumber not installed. Run: pip install pdfplumber")
    sys.exit(1)

try:
    import tiktoken
except ImportError:
    print("Error: tiktoken not installed. Run: pip install tiktoken")
    sys.exit(1)


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """Count tokens in text using tiktoken."""
    encoding = tiktoken.get_encoding(encoding_name)
    return len(encoding.encode(text))


def extract_text_with_pages(pdf_path: str) -> list[dict]:
    """
    Extract text from PDF with page numbers preserved.

    Returns:
        List of dicts with 'page_num' and 'text' keys
    """
    pages = []

    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append({
                "page_num": i,
                "text": text
            })

    return pages


def detect_line_numbers(text: str) -> bool:
    """
    Detect if deposition has line numbers (common format: number at start of line).
    """
    lines = text.split('\n')
    numbered_lines = 0

    for line in lines[:50]:  # Check first 50 lines
        if re.match(r'^\s*\d{1,2}\s+\S', line):
            numbered_lines += 1

    return numbered_lines > 10  # If more than 10 lines start with numbers


def parse_deposition_lines(page_text: str, page_num: int) -> list[dict]:
    """
    Parse deposition text into structured lines with line numbers.
    Handles standard deposition format with line numbers 1-25.

    Returns:
        List of dicts with 'page', 'line', and 'text' keys
    """
    lines = page_text.split('\n')
    parsed = []

    for line in lines:
        # Match line number at start (1-25 typical for depositions)
        match = re.match(r'^\s*(\d{1,2})\s+(.*)$', line)
        if match:
            line_num = int(match.group(1))
            text = match.group(2).strip()
            if 1 <= line_num <= 25 and text:
                parsed.append({
                    "page": page_num,
                    "line": line_num,
                    "text": text
                })
        elif line.strip():
            # Lines without numbers (headers, etc.)
            parsed.append({
                "page": page_num,
                "line": None,
                "text": line.strip()
            })

    return parsed


def format_chunk_with_citations(lines: list[dict], chunk_num: int) -> str:
    """
    Format a chunk of lines with page/line citations preserved.
    """
    output_lines = []
    current_page = None

    for item in lines:
        if item["page"] != current_page:
            current_page = item["page"]
            output_lines.append(f"\n--- Page {current_page} ---\n")

        if item["line"]:
            output_lines.append(f"[{item['page']}:{item['line']}] {item['text']}")
        else:
            output_lines.append(item['text'])

    return '\n'.join(output_lines)


def chunk_deposition(
    pages: list[dict],
    max_tokens: int = 4000,
    overlap_lines: int = 5
) -> list[str]:
    """
    Split deposition pages into chunks of approximately max_tokens.
    Includes overlap for context continuity.

    Args:
        pages: List of page dicts from extract_text_with_pages
        max_tokens: Target maximum tokens per chunk
        overlap_lines: Number of lines to overlap between chunks

    Returns:
        List of formatted text chunks with citations
    """
    # Parse all pages into lines with citations
    all_lines = []
    has_line_numbers = any(detect_line_numbers(p["text"]) for p in pages[:3])

    for page in pages:
        if has_line_numbers:
            parsed = parse_deposition_lines(page["text"], page["page_num"])
        else:
            # For PDFs without line numbers, create pseudo-lines
            for i, line in enumerate(page["text"].split('\n'), start=1):
                if line.strip():
                    all_lines.append({
                        "page": page["page_num"],
                        "line": i,
                        "text": line.strip()
                    })
            continue
        all_lines.extend(parsed)

    if not all_lines:
        return []

    # Build chunks
    chunks = []
    current_chunk_lines = []
    current_tokens = 0

    for line in all_lines:
        line_text = f"[{line['page']}:{line['line']}] {line['text']}" if line['line'] else line['text']
        line_tokens = count_tokens(line_text)

        if current_tokens + line_tokens > max_tokens and current_chunk_lines:
            # Save current chunk
            chunks.append(format_chunk_with_citations(current_chunk_lines, len(chunks) + 1))

            # Start new chunk with overlap
            overlap_start = max(0, len(current_chunk_lines) - overlap_lines)
            current_chunk_lines = current_chunk_lines[overlap_start:]
            current_tokens = sum(
                count_tokens(f"[{l['page']}:{l['line']}] {l['text']}" if l['line'] else l['text'])
                for l in current_chunk_lines
            )

        current_chunk_lines.append(line)
        current_tokens += line_tokens

    # Don't forget the last chunk
    if current_chunk_lines:
        chunks.append(format_chunk_with_citations(current_chunk_lines, len(chunks) + 1))

    return chunks


def save_chunks(chunks: list[str], output_dir: str, base_name: str) -> list[str]:
    """
    Save chunks to individual files.

    Returns:
        List of created file paths
    """
    os.makedirs(output_dir, exist_ok=True)
    created_files = []

    for i, chunk in enumerate(chunks, start=1):
        filename = f"{base_name}_chunk_{i:03d}.txt"
        filepath = os.path.join(output_dir, filename)

        # Add chunk header
        header = f"""# Deposition Chunk {i} of {len(chunks)}
# Source: {base_name}
# Note: Citations formatted as [Page:Line]

"""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(header + chunk)

        created_files.append(filepath)

    return created_files


def main():
    parser = argparse.ArgumentParser(
        description="Split deposition PDFs into chunks for LLM analysis"
    )
    parser.add_argument(
        "pdf_file",
        help="Path to the deposition PDF file"
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="../output/chunks",
        help="Output directory for chunks (default: ../output/chunks)"
    )
    parser.add_argument(
        "--chunk-size", "-s",
        type=int,
        default=4000,
        help="Target tokens per chunk (default: 4000)"
    )
    parser.add_argument(
        "--overlap", "-l",
        type=int,
        default=5,
        help="Lines to overlap between chunks (default: 5)"
    )

    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.pdf_file):
        print(f"Error: File not found: {args.pdf_file}")
        sys.exit(1)

    # Get base name for output files
    base_name = Path(args.pdf_file).stem

    print(f"Processing: {args.pdf_file}")
    print(f"Target chunk size: {args.chunk_size} tokens")

    # Extract text
    print("Extracting text from PDF...")
    pages = extract_text_with_pages(args.pdf_file)
    print(f"Extracted {len(pages)} pages")

    # Chunk the deposition
    print("Chunking deposition...")
    chunks = chunk_deposition(pages, args.chunk_size, args.overlap)
    print(f"Created {len(chunks)} chunks")

    # Save chunks
    output_dir = args.output_dir
    if not os.path.isabs(output_dir):
        output_dir = os.path.join(os.path.dirname(args.pdf_file), output_dir)

    print(f"Saving to: {output_dir}")
    created_files = save_chunks(chunks, output_dir, base_name)

    # Summary
    print("\n" + "="*50)
    print("CHUNKING COMPLETE")
    print("="*50)
    print(f"Input:  {args.pdf_file}")
    print(f"Output: {output_dir}")
    print(f"Chunks: {len(chunks)}")
    print("\nCreated files:")
    for f in created_files:
        tokens = count_tokens(open(f, encoding='utf-8').read())
        print(f"  - {os.path.basename(f)} ({tokens} tokens)")

    print("\nNext steps:")
    print("1. Fill out templates/case_context_template.md")
    print("2. Run each agent with the chunks + case context")
    print("3. See workflow.md for detailed instructions")


if __name__ == "__main__":
    main()
