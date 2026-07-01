from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class MessageCitation(Base):
    __tablename__ = "message_citations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    message_id: Mapped[int] = mapped_column(
        ForeignKey("chat_messages.id"), nullable=False
    )
    chunk_id: Mapped[int] = mapped_column(
        ForeignKey("document_chunks.id"), nullable=False
    )
    citation_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)

    message: Mapped["ChatMessage"] = relationship(
        "ChatMessage", back_populates="citations"
    )
    chunk: Mapped["DocumentChunk"] = relationship(
        "DocumentChunk", back_populates="citations"
    )
