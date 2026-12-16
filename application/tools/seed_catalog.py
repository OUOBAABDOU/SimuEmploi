"""Charge les exemples du catalogue dans PostgreSQL, de façon idempotente.

Usage depuis application/backend :
    .\\.venv\\Scripts\\python.exe ../tools/seed_catalog.py
La variable DATABASE_URL est requise ; les migrations Alembic doivent être
appliquées au préalable (alembic upgrade head).
"""

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from simuemploi.catalog.models import CatalogRecord
from simuemploi.catalog.postgres import create_engine_from_url
from simuemploi.catalog.tables import PublicationTable, ScenarioTable

EXAMPLES = (
    Path(__file__).resolve().parents[1]
    / "backend"
    / "src"
    / "simuemploi"
    / "catalog"
    / "examples.json"
)


def scenario_values(record: CatalogRecord) -> dict:
    item = record.scenario
    return {
        "id": item.id,
        "slug": item.slug,
        "version": item.version,
        "title": item.title,
        "summary": item.summary,
        "objective": item.objective,
        "domain": item.domain.value,
        "estimated_minutes": item.estimated_minutes,
        "country": item.country,
        "locale": item.locale,
        "modality": item.modality,
        "question_count": item.question_count,
        "content_status": item.content_status,
        "preparation": item.preparation,
        "questions": [q.model_dump(mode="json") for q in item.questions],
        "rubric": [c.model_dump(mode="json") for c in item.rubric],
    }


def seed(database_url: str) -> int:
    records = [
        CatalogRecord.model_validate(row)
        for row in json.loads(EXAMPLES.read_text(encoding="utf-8"))
    ]
    now = datetime.now(UTC)
    engine = create_engine_from_url(database_url)
    with Session(engine) as session, session.begin():
        for record in records:
            values = scenario_values(record)
            session.execute(
                pg_insert(ScenarioTable)
                .values({**values, "created_at": now})
                .on_conflict_do_update(
                    index_elements=["id"],
                    set_={key: values[key] for key in values},
                )
            )
            session.execute(
                pg_insert(PublicationTable)
                .values(
                    scenario_id=record.scenario.id,
                    visibility=record.visibility,
                    updated_at=now,
                )
                .on_conflict_do_update(
                    index_elements=["scenario_id"],
                    set_={"visibility": record.visibility, "updated_at": now},
                )
            )
    return len(records)


def main() -> int:
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        print("DATABASE_URL est requis.", file=sys.stderr)
        return 2
    count = seed(database_url)
    print(f"{count} scénarios publiés ou mis à jour dans le catalogue.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
