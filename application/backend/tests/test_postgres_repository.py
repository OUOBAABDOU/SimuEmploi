"""Essais du dépôt PostgreSQL ; nécessitent une base jetable via SIMUEMPLOI_TEST_DATABASE_URL."""

import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from simuemploi.catalog.models import CatalogRecord
from simuemploi.catalog.postgres import PostgresCatalogRepository, create_engine_from_url
from simuemploi.catalog.tables import Base, PublicationTable, ScenarioTable

DATABASE_URL = os.environ.get("SIMUEMPLOI_TEST_DATABASE_URL", "").strip()
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="SIMUEMPLOI_TEST_DATABASE_URL non définie")

EXAMPLES = Path(__file__).resolve().parents[1] / "src" / "simuemploi" / "catalog" / "examples.json"
HIDDEN_ID = UUID("44444444-4444-4444-8444-444444444444")


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    eng = create_engine_from_url(DATABASE_URL)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    now = datetime.now(UTC)
    records = [
        CatalogRecord.model_validate(row)
        for row in json.loads(EXAMPLES.read_text(encoding="utf-8"))
    ]
    with Session(eng) as session, session.begin():
        for record in records:
            item = record.scenario
            session.add(
                ScenarioTable(
                    id=item.id,
                    slug=item.slug,
                    version=item.version,
                    title=item.title,
                    summary=item.summary,
                    objective=item.objective,
                    domain=item.domain.value,
                    estimated_minutes=item.estimated_minutes,
                    country=item.country,
                    locale=item.locale,
                    modality=item.modality,
                    question_count=item.question_count,
                    content_status=item.content_status,
                    preparation=item.preparation,
                    questions=[q.model_dump(mode="json") for q in item.questions],
                    rubric=[c.model_dump(mode="json") for c in item.rubric],
                    created_at=now,
                )
            )
            session.add(
                PublicationTable(scenario_id=item.id, visibility=record.visibility, updated_at=now)
            )
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


def test_published_catalog_matches_examples(engine: Engine) -> None:
    repository = PostgresCatalogRepository(engine)
    published = repository.published()
    assert len(published) == 3
    detail = repository.get_published(published[0].id)
    assert detail is not None
    assert detail.questions == published[0].questions


def test_hidden_draft_is_not_returned(engine: Engine) -> None:
    repository = PostgresCatalogRepository(engine)
    assert repository.get_published(HIDDEN_ID) is None
