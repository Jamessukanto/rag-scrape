from pydantic import BaseModel, Field

from openstax_biology.models.block import Block


class PageDocument(BaseModel):
    slug: str
    title: str
    chapter: str | None = None
    section: str | None = None
    unit: str | None = None
    source_url: str
    blocks: list[Block] = Field(default_factory=list)
