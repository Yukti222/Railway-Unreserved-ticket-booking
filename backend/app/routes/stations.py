from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Station, TrainClass, TrainService, TrainStop
from app.schemas import (
    FareBreakdownSchema,
    FareQuoteSchema,
    StationSchema,
    StationTrainBoardItem,
)
from app.services.graph_fare_engine import calculate_distance, calculate_fare_breakdown
from app.services.live_train_provider import get_effective_train_status
from app.services.service_guard import check_service_availability

router = APIRouter(prefix="/api", tags=["stations and fares"])


def _escape_like_prefix(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


@router.get("/stations", response_model=list[StationSchema])
def search_stations(
    q: str = Query(min_length=1, max_length=120),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[Station]:
    term = q.strip()
    if not term:
        raise HTTPException(status_code=422, detail="Search query cannot be blank")

    code_term = term.upper()
    code_pattern = _escape_like_prefix(code_term)
    ordered_stations: list[Station] = []
    seen_codes: set[str] = set()

    exact_code_match = db.get(Station, code_term)
    if exact_code_match is not None:
        ordered_stations.append(exact_code_match)
        seen_codes.add(exact_code_match.station_code)

    code_matches = db.scalars(
        select(Station)
        .where(Station.station_code.like(code_pattern, escape="\\"))
        .order_by(Station.station_code)
        .limit(limit)
    )
    for station in code_matches:
        if station.station_code not in seen_codes and len(ordered_stations) < limit:
            ordered_stations.append(station)
            seen_codes.add(station.station_code)

    if len(ordered_stations) < limit:
        name_pattern = _escape_like_prefix(term)
        name_matches = db.scalars(
            select(Station)
            .where(Station.name.ilike(name_pattern, escape="\\"))
            .order_by(Station.name, Station.station_code)
            .limit(limit)
        )
        for station in name_matches:
            if station.station_code not in seen_codes:
                ordered_stations.append(station)
                seen_codes.add(station.station_code)
                if len(ordered_stations) == limit:
                    break

    return ordered_stations


@router.get(
    "/stations/{code}/trains", response_model=list[StationTrainBoardItem]
)
def get_station_trains(
    code: str,
    db: Session = Depends(get_db),
) -> list[StationTrainBoardItem]:
    station_code = code.upper()
    if db.get(Station, station_code) is None:
        raise HTTPException(status_code=404, detail=f"Unknown station: {station_code}")

    train_stops = db.execute(
        select(TrainStop, TrainService)
        .join(TrainService, TrainService.train_number == TrainStop.train_number)
        .where(TrainStop.station_code == station_code)
        .order_by(TrainStop.departure_time, TrainService.train_number)
    )
    board_items = []
    for stop, train in train_stops:
        status = get_effective_train_status(db, train.train_number)
        if status is None:
            raise HTTPException(
                status_code=503,
                detail=f"Live and local status unavailable for train {train.train_number}",
            )
        board_items.append(
            StationTrainBoardItem(
                train_number=train.train_number,
                name=train.name,
                stop_order=stop.stop_order,
                arrival_time=stop.arrival_time,
                departure_time=stop.departure_time,
                day_offset=stop.day_offset,
                service_status=status.service_status,
                delay_minutes=status.delay_minutes,
                status_source=status.source,
            )
        )
    return board_items


@router.get("/fare", response_model=FareQuoteSchema)
def get_fare_quote(
    source_station_code: str = Query(min_length=1, max_length=10),
    destination_station_code: str = Query(min_length=1, max_length=10),
    passenger_count: int = Query(default=1, ge=1, le=4),
    train_category: TrainClass = Query(default=TrainClass.ORDINARY),
    train_number: str | None = Query(default=None, min_length=1, max_length=20),
    db: Session = Depends(get_db),
) -> FareQuoteSchema:
    source_code = source_station_code.upper()
    destination_code = destination_station_code.upper()
    if db.get(Station, source_code) is None:
        raise HTTPException(status_code=404, detail=f"Unknown station: {source_code}")
    if db.get(Station, destination_code) is None:
        raise HTTPException(
            status_code=404, detail=f"Unknown station: {destination_code}"
        )

    try:
        distance = calculate_distance(db, source_code, destination_code)
        fare_breakdown = calculate_fare_breakdown(
            distance.distance_km, passenger_count, train_category
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    guard_result = (
        check_service_availability(db, train_number) if train_number else None
    )
    breakdown_schema = FareBreakdownSchema.model_validate(fare_breakdown)
    return FareQuoteSchema(
        source_station_code=source_code,
        destination_station_code=destination_code,
        distance_km=distance.distance_km,
        distance_status=distance.status,
        passenger_count=passenger_count,
        train_category=train_category,
        fare_breakdown=breakdown_schema,
        train_number=train_number,
        booking_blocked=guard_result.blocked if guard_result else False,
        block_reason=guard_result.reason if guard_result and guard_result.blocked else None,
        service_status=guard_result.service_status if guard_result else None,
        delay_minutes=guard_result.delay_minutes if guard_result else None,
        status_source=guard_result.status_source if guard_result else None,
    )
