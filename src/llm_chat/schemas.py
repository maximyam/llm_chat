"""Versioned ingestion contracts. Unknown applicability is never unrestricted."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Record):
    source_id: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str
    url: str
    source_type: Literal["airline_policy"] = "airline_policy"
    publisher: str
    airline: Literal["american", "delta"]
    topics: list[str]
    inventory_categories: list[str]
    inventory_key: str
    jurisdiction: str = "unknown"
    status: Literal["active", "blocked", "review", "retired"] = "review"
    permission_review: Literal["pending", "approved", "rejected"] = "pending"
    fetch_method: Literal["html", "link_only"] = "html"
    check_interval_days: int = Field(default=30, gt=0)
    last_checked_at: str | None = None
    notes: str = ""


class Location(Record):
    dom_path: str
    anchor: str | None = None


class Cell(Record):
    text: str
    header: bool
    rowspan: int = Field(default=1, ge=1)
    colspan: int = Field(default=1, ge=1)


class Block(Record):
    block_id: str
    kind: Literal["heading", "paragraph", "list_item", "table"]
    text: str
    heading_path: list[str]
    section_id: str
    parent_section_id: str | None
    location: Location
    links: list[dict[str, str]] = Field(default_factory=list)
    rows: list[list[Cell]] = Field(default_factory=list)
    caption: str | None = None


class Document(Record):
    schema_version: int = 1
    parser_version: str = "html-1"
    source_id: str
    source_version: str
    source_url: str
    title: str
    airline: Literal["american", "delta"]
    selector: str
    blocks: list[Block]
    quality_flags: list[str]


class Chunk(Record):
    chunk_id: str
    source_id: str
    source_version: str
    title: str
    source_url: str
    source_type: str = "airline_policy"
    publisher: str
    airline: Literal["american", "delta"]
    topics: list[str]
    jurisdiction: str = "unknown"
    heading_path: list[str]
    anchor: str | None
    page_numbers: list[int] = Field(default_factory=list)
    fare_classes: list[str] = Field(default_factory=list)
    routes: list[str] = Field(default_factory=list)
    operating_carrier: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    fetched_at: str | None
    reviewed_at: str | None = None
    verification_status: Literal["needs_review"] = "needs_review"
    section_id: str
    parent_section_id: str | None
    required_context_ids: list[str]
    applicability: list[dict] = Field(default_factory=list)
    locations: list[Location]
    quality_flags: list[str]
    text: str
