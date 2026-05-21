from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ChunkType(StrEnum):
    TEXT = "text"
    FIGURE = "figure"
    TABLE = "table"
    CALLOUT = "callout"


class Chunk(BaseModel):
    id: str
    chunk_type: ChunkType
    text: str
    image_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
