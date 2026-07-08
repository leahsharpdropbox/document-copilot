from __future__ import annotations

import re
from dataclasses import dataclass

PAGE_FOOTER_RE = re.compile(r"Form\s+10-K\s*\|\s*(\d+)\s*$", re.IGNORECASE)
SECTION_PART_RE = re.compile(r"^PART\s+[IVXLCMD]+$", re.IGNORECASE)
SECTION_ITEM_RE = re.compile(r"^Item\s+(\d+[A-Z]?)\.?\s*(.*)$", re.IGNORECASE)
MAX_SECTION_LENGTH = 512


@dataclass(frozen=True)
class ChunkSlice:
    text: str
    page: int | None
    section: str | None


@dataclass(frozen=True)
class LineSpan:
    start: int
    end: int
    page: int | None
    section: str | None


def _section_label(item_number: str, title: str) -> str:
    title = title.strip()
    if title:
        label = f"Item {item_number}. {title}"
    else:
        label = f"Item {item_number}."
    return label[:MAX_SECTION_LENGTH]


def _line_spans(text: str) -> tuple[str, list[LineSpan]]:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.strip():
        return normalized, []

    lines = normalized.split("\n")
    current_page: int | None = None
    current_section: str | None = None
    spans: list[LineSpan] = []
    offset = 0

    for index, line in enumerate(lines):
        stripped = line.strip()
        page_match = PAGE_FOOTER_RE.search(stripped)
        if page_match:
            current_page = int(page_match.group(1))

        if not stripped.startswith("|"):
            if SECTION_PART_RE.match(stripped):
                current_section = stripped.upper()[:MAX_SECTION_LENGTH]
            else:
                item_match = SECTION_ITEM_RE.match(stripped)
                if item_match:
                    current_section = _section_label(
                        item_match.group(1), item_match.group(2)
                    )

        line_start = offset
        line_end = offset + len(line)
        spans.append(
            LineSpan(
                start=line_start,
                end=line_end,
                page=current_page,
                section=current_section,
            )
        )
        offset = line_end + (1 if index < len(lines) - 1 else 0)

    return normalized, spans


def _metadata_for_range(
    spans: list[LineSpan],
    start: int,
    end: int,
) -> tuple[int | None, str | None]:
    overlapping = [span for span in spans if span.end > start and span.start < end]
    if not overlapping:
        return None, None

    page = next((span.page for span in reversed(overlapping) if span.page is not None), None)
    section = next(
        (span.section for span in reversed(overlapping) if span.section is not None),
        None,
    )
    return page, section


def chunk_text(
    text: str,
    *,
    chunk_size: int = 1500,
    overlap: int = 200,
) -> list[ChunkSlice]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    normalized, spans = _line_spans(text)
    normalized = normalized.strip()
    if not normalized:
        return []

    if len(normalized) <= chunk_size:
        page, section = _metadata_for_range(spans, 0, len(normalized))
        return [ChunkSlice(text=normalized, page=page, section=section)]

    chunks: list[ChunkSlice] = []
    start = 0
    text_len = len(normalized)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunk_text_value = normalized[start:end].strip()
        if chunk_text_value:
            page, section = _metadata_for_range(spans, start, end)
            chunks.append(
                ChunkSlice(text=chunk_text_value, page=page, section=section)
            )
        if end >= text_len:
            break
        start = end - overlap

    return chunks
