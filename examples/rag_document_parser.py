"""Two-tier RAG document ingestion triage (OK vs NEEDS_OCR) via Apify REST API.

Runs incoming PDF, Office (DOCX/XLSX/PPTX), EPUB, CSV, HTML, and TXT URLs
through manganese/rag-document-table-parser first:
  - status == "OK"        -> Upsert tiktoken chunks + structured tables into vector DB
                             ($0.004/doc up to 50 pages; $0.003 per extra 50 pages)
  - status == "NEEDS_OCR" -> Scanned/image-only PDF (<20 chars/page), billed $0.00;
                             route only these URLs to a separate OCR or Vision worker
  - status == "ERROR"     -> Failed download or unsupported/blocked file, billed $0.00

Actor: https://apify.com/manganese/rag-document-table-parser
Dependencies: pip install httpx
Environment:
    APIFY_TOKEN  Apify API token (required)
"""

from __future__ import annotations

import os
import sys
from typing import Any

import httpx

ACTOR_SYNC_URL = (
    "https://api.apify.com/v2/acts/manganese~rag-document-table-parser"
    "/run-sync-get-dataset-items"
)


def parse_and_triage_documents(
    token: str,
    urls: list[str],
    *,
    chunk_size_tokens: int = 512,
    chunk_overlap_tokens: int = 64,
    max_pages_per_document: int = 50,
    max_total_charge_usd: str = "0.25",
) -> tuple[list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    payload = {
        "urls": urls,
        "chunkSizeTokens": chunk_size_tokens,
        "chunkOverlapTokens": chunk_overlap_tokens,
        "extractTables": True,
        # Omit full markdown when storing chunks + tables to halve payload size
        "includeMarkdown": False,
        "includeChunks": True,
        "maxPagesPerDocument": max_pages_per_document,
        "maxFileSizeMb": 15,
        "concurrency": 3,
    }

    response = httpx.post(
        ACTOR_SYNC_URL,
        headers={"Authorization": f"Bearer {token}"},
        params={"maxTotalChargeUsd": max_total_charge_usd},
        json=payload,
        timeout=180.0,
    )
    response.raise_for_status()
    items: list[dict[str, Any]] = response.json()

    ready_for_vector_db = [doc for doc in items if doc.get("status") == "OK"]
    needs_ocr_urls = [doc["url"] for doc in items if doc.get("status") == "NEEDS_OCR"]
    failed_docs = [doc for doc in items if doc.get("status") == "ERROR"]

    return ready_for_vector_db, needs_ocr_urls, failed_docs


def main() -> int:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("Error: set the APIFY_TOKEN environment variable first.", file=sys.stderr)
        return 1

    sample_urls = [
        "https://raw.githubusercontent.com/jsvine/pdfplumber/stable/examples/pdfs/background-checks.pdf",
    ]

    ok_docs, ocr_queue, errors = parse_and_triage_documents(token, sample_urls)

    print(
        f"Triage summary: {len(ok_docs)} OK | "
        f"{len(ocr_queue)} NEEDS_OCR ($0) | "
        f"{len(errors)} ERROR ($0)\n"
    )

    for doc in ok_docs:
        tables = doc.get("tables") or []
        chunks = doc.get("chunks") or []
        print(
            f"[OK] {doc.get('title') or doc['url']}\n"
            f"  Format: {doc['detectedFormat']} | Pages: {doc['pageCount']} | "
            f"Tokens: {doc['tokenCount']} | Tables: {len(tables)} | Chunks: {len(chunks)}"
        )
        if tables:
            first_table = tables[0]
            print(
                f"  First table ({first_table.get('pageOrSheet')}): "
                f"headers={first_table.get('headers')} "
                f"rows={len(first_table.get('rows') or [])}"
            )
        if chunks:
            first_chunk = chunks[0]
            print(
                f"  Chunk #0: {first_chunk['tokenCount']} tokens "
                f"(pages {first_chunk.get('pageRange')})"
            )

    if ocr_queue:
        print("\nRoute to OCR worker ($0 parser charge):")
        for url in ocr_queue:
            print(f"  - {url}")

    if errors:
        print("\nFailed URLs ($0 parser charge):")
        for item in errors:
            print(f"  - {item['url']}: {item.get('error')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
