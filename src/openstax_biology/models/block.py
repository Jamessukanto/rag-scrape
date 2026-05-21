from enum import StrEnum

from pydantic import BaseModel, Field


class BlockType(StrEnum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    FIGURE = "figure"
    TABLE = "table"
    CALLOUT = "callout"


class Block(BaseModel):
    block_type: BlockType
    text: str = ""
    heading_level: int | None = None
    image_url: str | None = None
    figure_number: str | None = None
    table_html: str | None = None
    callout_title: str | None = None
    order: int = Field(default=0, description="Order within page")
