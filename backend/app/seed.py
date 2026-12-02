import json
import logging
from datetime import time
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import ServiceStatus, Station, StationEdge, TrainService, TrainStop

logger = logging.getLogger(__name__)
DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_json(filename: str) -> list[dict[str, Any]]:
    with (DATA_DIR / filename).open(encoding="utf-8") as data_file:
        data: object = json.load(data_file)
    if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
        raise ValueError(f"{filename} must contain a JSON array of objects")
    return data


def _seed_if_empty(
    session: Session,
    model: type,
    rows: list[dict[str, Any]],
    filename: str,
) -> int:
    existing_count = session.scalar(select(func.count()).select_from(model))
    if existing_count:
        logger.info(
            "Skipped %s: table already contains %d rows",
            model.__tablename__,
            existing_count,
        )
        return 0

    session.add_all(model(**row) for row in rows)
    session.flush()
    logger.info("Seeded %d rows into %s from %s", len(rows), model.__tablename__, filename)
    return len(rows)


def _parse_time(value: str | None) -> time | None:
    return time.fromisoformat(value) if value is not None else None


def seed_data() -> dict[str, int]:
    Base.metadata.create_all(bind=engine)
    station_rows = _load_json("stations_india.json")
    edge_rows = _load_json("station_edges_india.json")
    schedule_rows = _load_json("train_schedules_india.json")

    with SessionLocal.begin() as session:
        seeded_counts = {
            "stations": _seed_if_empty(
                session, Station, station_rows, "stations_india.json"
            ),
            "station_edges": _seed_if_empty(
                session, StationEdge, edge_rows, "station_edges_india.json"
            ),
        }

        services = [
            TrainService(
                train_number=row["train_number"],
                name=row["name"],
                service_status=ServiceStatus(row["service_status"]),
            )
            for row in schedule_rows
        ]
        seeded_counts["train_services"] = _seed_if_empty(
            session,
            TrainService,
            [
                {
                    "train_number": service.train_number,
                    "name": service.name,
                    "service_status": service.service_status,
                }
                for service in services
            ],
            "train_schedules_india.json",
        )

        stop_rows = [
            {
                "train_number": schedule["train_number"],
                "station_code": stop["station_code"],
                "stop_order": stop["stop_order"],
                "arrival_time": _parse_time(stop["arrival_time"]),
                "departure_time": _parse_time(stop["departure_time"]),
                "day_offset": stop["day_offset"],
            }
            for schedule in schedule_rows
            for stop in schedule["stops"]
        ]
        seeded_counts["train_stops"] = _seed_if_empty(
            session, TrainStop, stop_rows, "train_schedules_india.json"
        )

    logger.info("Seed complete: %s", seeded_counts)
    return seeded_counts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    seed_data()
