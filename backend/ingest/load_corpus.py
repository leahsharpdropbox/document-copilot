"""Load converted markdown filings into source_documents and document_chunks.

Run from the repo root:

    uv run --project backend python backend/ingest/load_corpus.py
    uv run --project backend python backend/ingest/load_corpus.py --skip-embeddings
    uv run --project backend python backend/ingest/load_corpus.py --embed-only
    uv run --project backend python backend/ingest/load_corpus.py --rechunk --skip-embeddings
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.document_chunk import DocumentChunk
from app.database.source_document import SourceDocument
from app.embeddings.gemini import embed_documents
from ingest.chunking import chunk_text

REPO_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_DIR = REPO_ROOT / "data" / "markdown"
MANIFEST_PATH = MARKDOWN_DIR / "manifest.json"


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def load_manifest() -> dict:
    if not MANIFEST_PATH.is_file():
        raise FileNotFoundError(
            f"Missing {MANIFEST_PATH}. Run convert_to_markdown.py first."
        )
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def fiscal_year_from_filing(filing: dict) -> str:
    report_date = filing.get("report_date") or filing.get("filing_date", "")
    return report_date[:4]


def document_title_for(filing: dict) -> str:
    ticker = filing["ticker"]
    form = filing.get("form", "10-K")
    year = fiscal_year_from_filing(filing)
    return f"{ticker} {form} FY{year}"


def markdown_path_for(filing: dict) -> Path:
    return MARKDOWN_DIR / Path(filing["local_path"])


def filing_metadata(filing: dict) -> tuple[str, str, str]:
    return (
        filing["ticker"],
        filing.get("form", "10-K"),
        fiscal_year_from_filing(filing),
    )


def delete_chunks_for_document(session: Session, source_document_id: int) -> None:
    session.execute(
        delete(DocumentChunk).where(
            DocumentChunk.source_document_id == source_document_id
        )
    )


def ingest_filing(
    session: Session,
    filing: dict,
    *,
    skip_embeddings: bool,
    rechunk: bool,
) -> SourceDocument | None:
    accession_number = filing["accession_number"]
    ticker, filing_type, fiscal_year = filing_metadata(filing)
    existing = session.scalar(
        select(SourceDocument).where(
            SourceDocument.accession_number == accession_number
        )
    )
    if existing is not None:
        chunk_count = session.scalar(
            select(func.count())
            .select_from(DocumentChunk)
            .where(DocumentChunk.source_document_id == existing.id)
        )
        if chunk_count and not rechunk:
            print(f"Skipping existing {accession_number}")
            return None
        if chunk_count and rechunk:
            print(f"Rechunking {accession_number}")
            delete_chunks_for_document(session, existing.id)
        source_document = existing
        content = source_document.content
    else:
        md_path = markdown_path_for(filing)
        if not md_path.is_file():
            raise FileNotFoundError(f"Markdown file not found: {md_path}")

        content = md_path.read_text(encoding="utf-8")
        source_document = SourceDocument(
            accession_number=accession_number,
            company=ticker,
            filing_type=filing_type,
            fiscal_year=fiscal_year,
            document_title=document_title_for(filing),
            source_url=filing.get("source_url"),
            content=content,
            page_count=None,
        )
        session.add(source_document)
        session.flush()

    chunks = chunk_text(content)
    if skip_embeddings:
        embeddings: list[list[float] | None] = [None] * len(chunks)
    else:
        embeddings = embed_documents([chunk.text for chunk in chunks])
    for index, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
        session.add(
            DocumentChunk(
                source_document_id=source_document.id,
                chunk_index=index,
                text=chunk.text,
                page=chunk.page,
                section=chunk.section,
                ticker=ticker,
                filing_type=filing_type,
                fiscal_year=fiscal_year,
                embedding=embedding,
            )
        )

    print(
        f"Ingested {accession_number} "
        f"({source_document.company} FY{source_document.fiscal_year}, "
        f"{len(chunks)} chunks)"
    )
    return source_document


def embed_filing_chunks(engine, filing: dict) -> int:
    accession_number = filing["accession_number"]
    with Session(engine) as session:
        source_document = session.scalar(
            select(SourceDocument).where(
                SourceDocument.accession_number == accession_number
            )
        )
        if source_document is None:
            print(f"Skipping {accession_number} — not in source_documents")
            return 0

        chunks = session.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.source_document_id == source_document.id)
            .where(DocumentChunk.embedding.is_(None))
            .order_by(DocumentChunk.chunk_index)
        ).all()
        if not chunks:
            print(f"Skipping {accession_number} — all chunks already embedded")
            return 0

        chunk_ids = [chunk.id for chunk in chunks]
        texts = [chunk.text for chunk in chunks]
        company = source_document.company
        fiscal_year = source_document.fiscal_year

    embeddings = embed_documents(texts)

    with Session(engine) as session:
        for chunk_id, embedding in zip(chunk_ids, embeddings, strict=True):
            chunk = session.get(DocumentChunk, chunk_id)
            if chunk is None:
                raise RuntimeError(f"Chunk {chunk_id} missing during embed update")
            chunk.embedding = embedding
        session.commit()

    print(
        f"Embedded {accession_number} "
        f"({company} FY{fiscal_year}, "
        f"{len(chunk_ids)} chunks)"
    )
    return len(chunk_ids)


def ingest_corpus(*, skip_embeddings: bool, rechunk: bool) -> int:
    manifest = load_manifest()
    engine = create_engine(_normalize_database_url(settings.database_url))

    ingested = 0
    failures: list[str] = []

    with Session(engine) as session:
        for filing in manifest.get("filings", []):
            try:
                if (
                    ingest_filing(
                        session,
                        filing,
                        skip_embeddings=skip_embeddings,
                        rechunk=rechunk,
                    )
                    is not None
                ):
                    session.commit()
                    ingested += 1
            except Exception as exc:
                session.rollback()
                accession = filing.get("accession_number", "unknown")
                message = f"{accession}: {exc}"
                failures.append(message)
                print(f"Failed {message}", file=sys.stderr)

        if failures:
            raise RuntimeError(
                f"Ingestion failed for {len(failures)} filing(s): "
                + "; ".join(failures[:5])
                + ("..." if len(failures) > 5 else "")
            )

    return ingested


def embed_corpus_only() -> int:
    manifest = load_manifest()
    engine = create_engine(_normalize_database_url(settings.database_url))

    embedded_chunks = 0
    failures: list[str] = []

    for filing in manifest.get("filings", []):
        try:
            count = embed_filing_chunks(engine, filing)
            embedded_chunks += count
        except Exception as exc:
            accession = filing.get("accession_number", "unknown")
            message = f"{accession}: {exc}"
            failures.append(message)
            print(f"Failed {message}", file=sys.stderr)

    if failures:
        print(
            f"Completed with {len(failures)} failure(s). "
            "Re-run --embed-only to continue.",
            file=sys.stderr,
        )

    return embedded_chunks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load markdown corpus into Supabase")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--skip-embeddings",
        action="store_true",
        help="Store source documents and chunks without Gemini embeddings",
    )
    mode.add_argument(
        "--embed-only",
        action="store_true",
        help="Fill missing embeddings for existing chunks only",
    )
    parser.add_argument(
        "--rechunk",
        action="store_true",
        help="Delete and recreate chunks for filings that already exist",
    )
    args = parser.parse_args()

    if args.embed_only:
        count = embed_corpus_only()
        print(f"Embedded {count} chunk(s)")
    else:
        count = ingest_corpus(
            skip_embeddings=args.skip_embeddings,
            rechunk=args.rechunk,
        )
        print(f"Ingested {count} filing(s) into source_documents")
