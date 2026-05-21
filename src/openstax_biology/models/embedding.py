from typing import Any

from pydantic import BaseModel, Field


class EmbeddingRecord(BaseModel):
    id: str
    vector: list[float]
    model: str
    metadata: dict[str, Any] = Field(default_factory=dict)
