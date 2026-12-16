"""Tables du catalogue : versions de scénarios immuables et visibilité de publication."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ScenarioTable(Base):
    __tablename__ = "catalog_scenarios"
    __table_args__ = (
        UniqueConstraint("slug", "version", name="uq_catalog_scenarios_slug_version"),
        CheckConstraint("version >= 1", name="ck_catalog_scenarios_version"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    slug: Mapped[str] = mapped_column(String(100))
    version: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(150))
    summary: Mapped[str] = mapped_column(String(500))
    objective: Mapped[str] = mapped_column(String(20))
    domain: Mapped[str] = mapped_column(String(20))
    estimated_minutes: Mapped[int] = mapped_column(Integer)
    country: Mapped[str] = mapped_column(String(2))
    locale: Mapped[str] = mapped_column(String(5))
    modality: Mapped[str] = mapped_column(String(10))
    question_count: Mapped[int] = mapped_column(Integer)
    content_status: Mapped[str] = mapped_column(String(40))
    preparation: Mapped[list[Any]] = mapped_column(JSONB)
    questions: Mapped[list[Any]] = mapped_column(JSONB)
    rubric: Mapped[list[Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PublicationTable(Base):
    __tablename__ = "catalog_publications"
    __table_args__ = (
        CheckConstraint(
            "visibility IN ('published', 'draft')", name="ck_catalog_publications_visibility"
        ),
    )

    scenario_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("catalog_scenarios.id"), primary_key=True
    )
    visibility: Mapped[str] = mapped_column(String(10))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    scenario: Mapped[ScenarioTable] = relationship()
