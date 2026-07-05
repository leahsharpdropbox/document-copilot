"""Load converted markdown filings into source_documents and document_chunks.

Run from the repo root:

    uv run --project backend python backend/ingest/load_corpus.py
    uv run --project backend python backend/ingest/load_corpus.py --skip-embeddings
    uv run --project backend python backend/ingest/load_corpus.py --embed-only
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from openai import OpenAI
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.document_chunk import DocumentChunk
from app.database.source_document import SourceDocument
from ingest.chunking import chunk_text

REPO_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_DIR = REPO_ROOT / "data" / "markdown"
MANIFEST_PATH = MARKDOWN_DIR / "manifest.json"
EMBED_BATCH_SIZE = 64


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


def embed_texts(client: OpenAI, texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    embeddings: list[list[float]] = []
    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        batch = texts[start : start + EMBED_BATCH_SIZE]
        response = client.embeddings.create(
            model=settings.openai_embedding_model,
            input=batch,
            dimensions=settings.openai_embedding_dimensions,
        )
        embeddings.extend(item.embedding for item in response.data)
    return embeddings


def ingest_filing(
    session: Session,
    client: OpenAI | None,
    filing: dict,
    *,
    skip_embeddings: bool,
) -> SourceDocument | None:
    accession_number = filing["accession_number"]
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
        if chunk_count:
            print(f"Skipping existing {accession_number}")
            return None
        print(f"Completing chunks for existing {accession_number}")
        source_document = existing
        content = source_document.content
    else:
        md_path = markdown_path_for(filing)
        if not md_path.is_file():
            raise FileNotFoundError(f"Markdown file not found: {md_path}")

        content = md_path.read_text(encoding="utf-8")
        source_document = SourceDocument(
            accession_number=accession_number,
            company=filing["ticker"],
            filing_type=filing.get("form", "10-K"),
            fiscal_year=fiscal_year_from_filing(filing),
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
        if client is None:
            raise RuntimeError("OpenAI client required when embeddings are enabled")
        embeddings = embed_texts(client, chunks)
    for index, (text, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
        session.add(
            DocumentChunk(
                source_document_id=source_document.id,
                chunk_index=index,
                text=text,
                embedding=embedding,
            )
        )

    print(
        f"Ingested {accession_number} "
        f"({source_document.company} FY{source_document.fiscal_year}, "
        f"{len(chunks)} chunks)"
    )
    return source_document


def embed_filing_chunks(
    session: Session,
    client: OpenAI,
    filing: dict,
) -> int:
    accession_number = filing["accession_number"]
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

    embeddings = embed_texts(client, [chunk.text for chunk in chunks])
    for chunk, embedding in zip(chunks, embeddings, strict=True):
        chunk.embedding = embedding

    print(
        f"Embedded {accession_number} "
        f"({source_document.company} FY{source_document.fiscal_year}, "
        f"{len(chunks)} chunks)"
    )
    return len(chunks)


def ingest_corpus(*, skip_embeddings: bool) -> int:
    manifest = load_manifest()
    engine = create_engine(_normalize_database_url(settings.database_url))
    client = None if skip_embeddings else OpenAI(api_key=settings.openai_api_key)

    ingested = 0
    failures: list[str] = []

    with Session(engine) as session:
        for filing in manifest.get("filings", []):
            try:
                if (
                    ingest_filing(
                        session,
                        client,
                        filing,
                        skip_embeddings=skip_embeddings,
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
    client = OpenAI(api_key=settings.openai_api_key)

    embedded_chunks = 0
    failures: list[str] = []

    with Session(engine) as session:
        for filing in manifest.get("filings", []):
            try:
                count = embed_filing_chunks(session, client, filing)
                if count:
                    session.commit()
                    embedded_chunks += count
            except Exception as exc:
                session.rollback()
                accession = filing.get("accession_number", "unknown")
                message = f"{accession}: {exc}"
                failures.append(message)
                print(f"Failed {message}", file=sys.stderr)

        if failures:
            raise RuntimeError(
                f"Embedding failed for {len(failures)} filing(s): "
                + "; ".join(failures[:5])
                + ("..." if len(failures) > 5 else "")
            )

    return embedded_chunks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load markdown corpus into Supabase")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--skip-embeddings",
        action="store_true",
        help="Store source documents and chunks without OpenAI embeddings",
    )
    mode.add_argument(
        "--embed-only",
        action="store_true",
        help="Fill missing embeddings for existing chunks only",
    )
    args = parser.parse_args()

    if args.embed_only:
        count = embed_corpus_only()
        print(f"Embedded {count} chunk(s)")
    else:
        count = ingest_corpus(skip_embeddings=args.skip_embeddings)
        print(f"Ingested {count} filing(s) into source_documents")
