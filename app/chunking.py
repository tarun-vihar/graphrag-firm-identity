from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from .models import DocumentChunk, IngestionRequest


@dataclass(frozen=True)
class StructureAwareChunker:
    max_tokens: int = 180

    def chunk(self, request: IngestionRequest) -> list[DocumentChunk]:
        sections = re.split(r"(?m)^(?=#+\s|[A-Z][A-Z0-9 &/-]{4,}:)", request.text)
        chunks: list[DocumentChunk] = []
        offset = 0
        for section in filter(str.strip, sections):
            words = section.split()
            for start in range(0, len(words), self.max_tokens):
                text = " ".join(words[start : start + self.max_tokens])
                begin = request.text.find(text, offset)
                begin = begin if begin >= 0 else offset
                end = begin + len(text)
                digest = hashlib.sha256(
                    f"{request.document_id}:{begin}:{text}".encode()
                ).hexdigest()
                chunks.append(
                    DocumentChunk(
                        document_id=request.document_id,
                        source_uri=request.source_uri,
                        text=text,
                        content_hash=digest,
                        publisher=request.publisher,
                        published_at=request.published_at,
                        section=section.splitlines()[0][:120] if section.splitlines() else None,
                        start_offset=begin,
                        end_offset=end,
                    )
                )
                offset = end
        return chunks
