"""Dépôt catalogue sur PostgreSQL, derrière le port CatalogRepository."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from simuemploi.catalog.models import ScenarioDetail
from simuemploi.catalog.tables import PublicationTable, ScenarioTable


class PostgresCatalogRepository:
    """Lit les versions publiées ; les scénarios immuables sont relus via les modèles Pydantic."""

    def __init__(self, engine: Engine) -> None:
        self._sessions = sessionmaker(bind=engine, expire_on_commit=False)

    @contextmanager
    def _session(self) -> Iterator[Session]:
        with self._sessions() as session:
            yield session

    @staticmethod
    def _to_detail(row: ScenarioTable) -> ScenarioDetail:
        return ScenarioDetail.model_validate(
            {
                "id": row.id,
                "slug": row.slug,
                "version": row.version,
                "title": row.title,
                "summary": row.summary,
                "objective": row.objective,
                "domain": row.domain,
                "estimated_minutes": row.estimated_minutes,
                "country": row.country,
                "locale": row.locale,
                "modality": row.modality,
                "question_count": row.question_count,
                "content_status": row.content_status,
                "preparation": row.preparation,
                "questions": row.questions,
                "rubric": row.rubric,
            }
        )

    def _published_rows(self, session: Session) -> list[ScenarioTable]:
        statement = (
            select(ScenarioTable)
            .join(PublicationTable, PublicationTable.scenario_id == ScenarioTable.id)
            .where(PublicationTable.visibility == "published")
            .order_by(ScenarioTable.slug, ScenarioTable.version)
        )
        return list(session.scalars(statement))

    def published(self) -> tuple[ScenarioDetail, ...]:
        with self._session() as session:
            return tuple(self._to_detail(row) for row in self._published_rows(session))

    def get_published(self, scenario_id: UUID) -> ScenarioDetail | None:
        with self._session() as session:
            statement = (
                select(ScenarioTable)
                .join(PublicationTable, PublicationTable.scenario_id == ScenarioTable.id)
                .where(
                    ScenarioTable.id == scenario_id,
                    PublicationTable.visibility == "published",
                )
            )
            row = session.scalars(statement).first()
            return self._to_detail(row) if row is not None else None


def create_engine_from_url(database_url: str) -> Engine:
    """URL attendue : postgresql+psycopg://user:pass@host:5432/dbname"""
    return create_engine(database_url, pool_pre_ping=True)
