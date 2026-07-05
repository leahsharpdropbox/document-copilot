"""Convert downloaded SEC HTML filings to Markdown with Docling.

Run from the repo root (uses docling from backend dev dependencies):

    uv run --project backend --group dev python data/convert_to_markdown.py
"""
from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from docling.backend.html_backend import HTMLDocumentBackend
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import InputDocument

DATA_DIR = Path(__file__).resolve().parent
DOWNLOADS_DIR = DATA_DIR / "downloads"
DOWNLOADS_MANIFEST = DOWNLOADS_DIR / "manifest.json"
OUTPUT_DIR = DATA_DIR / "markdown"
OUTPUT_MANIFEST = OUTPUT_DIR / "manifest.json"
SKIP_EXISTING = True


def load_downloads_manifest() -> dict:
    if not DOWNLOADS_MANIFEST.is_file():
        raise FileNotFoundError(
            f"Missing {DOWNLOADS_MANIFEST}. Run `uv run data/download.py` first."
        )
    return json.loads(DOWNLOADS_MANIFEST.read_text(encoding="utf-8"))


def html_path_for_filing(filing: dict) -> Path:
    return DOWNLOADS_DIR / Path(filing["local_path"])


def markdown_path_for_html(html_path: Path) -> Path:
    relative = html_path.relative_to(DOWNLOADS_DIR)
    return OUTPUT_DIR / relative.with_suffix(".md")


def convert_html_to_markdown(html_path: Path) -> str:
    input_doc = InputDocument(
        path_or_stream=html_path,
        format=InputFormat.HTML,
        backend=HTMLDocumentBackend,
    )
    if not input_doc.valid:
        raise ValueError(f"Could not load HTML: {html_path}")
    return input_doc._backend.convert().export_to_markdown()


def convert_filing(filing: dict) -> dict:
    html_path = html_path_for_filing(filing)
    if not html_path.is_file():
        raise FileNotFoundError(f"HTML file not found: {html_path}")

    md_path = markdown_path_for_html(html_path)
    md_path.parent.mkdir(parents=True, exist_ok=True)

    if SKIP_EXISTING and md_path.is_file():
        print(f"Skipping existing {md_path.relative_to(DATA_DIR)}")
    else:
        print(f"Converting {html_path.relative_to(DATA_DIR)}")
        md_path.write_text(convert_html_to_markdown(html_path), encoding="utf-8")

    return {
        **filing,
        "html_local_path": str(html_path.relative_to(DATA_DIR)),
        "local_path": str(md_path.relative_to(OUTPUT_DIR)),
    }


def convert_all_filings() -> dict:
    source_manifest = load_downloads_manifest()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    converted_filings: list[dict] = []
    failures: list[str] = []

    for filing in source_manifest.get("filings", []):
        try:
            converted_filings.append(convert_filing(filing))
        except Exception as exc:
            ticker = filing.get("ticker", "unknown")
            accession = filing.get("accession_number", "unknown")
            message = f"{ticker} {accession}: {exc}"
            failures.append(message)
            print(f"Failed {message}", file=sys.stderr)

    manifest = {
        "source": source_manifest.get("source", "SEC EDGAR"),
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "form": source_manifest.get("form", "10-K"),
        "converted_count": len(converted_filings),
        "source_manifest": str(DOWNLOADS_MANIFEST.relative_to(DATA_DIR)),
        "filings": converted_filings,
    }
    if failures:
        manifest["failures"] = failures

    OUTPUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    result = convert_all_filings()
    print(
        f"Converted {result['converted_count']} filing(s) to {OUTPUT_DIR.relative_to(DATA_DIR)}"
    )
    print(f"Manifest: {OUTPUT_MANIFEST.relative_to(DATA_DIR)}")
    if result.get("failures"):
        print(f"{len(result['failures'])} conversion(s) failed.", file=sys.stderr)
        sys.exit(1)
