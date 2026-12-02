import heapq
import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from enum import Enum

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Station, StationEdge, TrainClass

EARTH_RADIUS_KM = 6371.0088
FALLBACK_DISTANCE_MULTIPLIER = 1.25

# Prototype tariff in paise per km; not an official Indian Railways fare table.
MINIMUM_FARE_PAISE = 500
FARE_ROUNDING_SLAB_PAISE = 500
SUPERFAST_SURCHARGE_PAISE = 1500
PROTOTYPE_CONVENIENCE_FEE_PER_PASSENGER_PAISE = 500
PAISE_PER_KM = {
    TrainClass.ORDINARY: Decimal("50"),
    TrainClass.EXPRESS: Decimal("60"),
    TrainClass.SUPERFAST: Decimal("60"),
}


class DistanceStatus(str, Enum):
    GRAPH = "GRAPH"
    ESTIMATED_FALLBACK = "ESTIMATED_FALLBACK"


@dataclass(frozen=True)
class DistanceResult:
    distance_km: float
    status: DistanceStatus


@dataclass(frozen=True)
class FareBreakdown:
    base_fare_paise: int
    convenience_fee_paise: int
    total_fare_paise: int
    tariff_mode: str = "PROTOTYPE_NO_GST"


def _haversine_km(source: Station, destination: Station) -> float:
    coordinates = (
        source.latitude,
        source.longitude,
        destination.latitude,
        destination.longitude,
    )
    if any(value is None or not math.isfinite(value) for value in coordinates):
        raise ValueError("Disconnected stations require valid latitude and longitude")

    source_lat, source_lon, destination_lat, destination_lon = map(
        math.radians, coordinates
    )
    if not (-math.pi / 2 <= source_lat <= math.pi / 2) or not (
        -math.pi / 2 <= destination_lat <= math.pi / 2
    ):
        raise ValueError("Station latitude must be between -90 and 90 degrees")
    if not (-math.pi <= source_lon <= math.pi) or not (
        -math.pi <= destination_lon <= math.pi
    ):
        raise ValueError("Station longitude must be between -180 and 180 degrees")

    latitude_delta = destination_lat - source_lat
    longitude_delta = destination_lon - source_lon
    haversine = (
        math.sin(latitude_delta / 2) ** 2
        + math.cos(source_lat)
        * math.cos(destination_lat)
        * math.sin(longitude_delta / 2) ** 2
    )
    arc = 2 * math.asin(math.sqrt(min(1.0, max(0.0, haversine))))
    return EARTH_RADIUS_KM * arc


def calculate_distance(
    session: Session, source_station_code: str, destination_station_code: str
) -> DistanceResult:
    source = session.get(Station, source_station_code)
    destination = session.get(Station, destination_station_code)
    if source is None:
        raise ValueError(f"Unknown source station: {source_station_code}")
    if destination is None:
        raise ValueError(f"Unknown destination station: {destination_station_code}")
    if source_station_code == destination_station_code:
        return DistanceResult(0.0, DistanceStatus.GRAPH)

    shortest_distances = {source_station_code: 0.0}
    frontier = [(0.0, source_station_code)]

    while frontier:
        current_distance, current_code = heapq.heappop(frontier)
        if current_distance > shortest_distances[current_code]:
            continue
        if current_code == destination_station_code:
            return DistanceResult(current_distance, DistanceStatus.GRAPH)

        edges = session.scalars(
            select(StationEdge).where(
                or_(
                    StationEdge.source_station_code == current_code,
                    StationEdge.destination_station_code == current_code,
                )
            )
        )
        for edge in edges:
            if edge.source_station_code == current_code:
                neighbor_code = edge.destination_station_code
            else:
                neighbor_code = edge.source_station_code

            edge_distance = edge.distance_km
            if not math.isfinite(edge_distance) or edge_distance < 0:
                raise ValueError(f"Invalid distance on edge {edge.id}")

            candidate_distance = current_distance + edge_distance
            if candidate_distance < shortest_distances.get(
                neighbor_code, math.inf
            ):
                shortest_distances[neighbor_code] = candidate_distance
                heapq.heappush(frontier, (candidate_distance, neighbor_code))

    estimated_distance = (
        _haversine_km(source, destination) * FALLBACK_DISTANCE_MULTIPLIER
    )
    return DistanceResult(estimated_distance, DistanceStatus.ESTIMATED_FALLBACK)


def calculate_fare(
    distance_km: float,
    passenger_count: int,
    train_category: TrainClass | str,
) -> int:
    """Return total prototype base fare in paise, rounded per passenger to ₹5 slabs.

    Ordinary is 50 paise/km; Express is 60 paise/km; Superfast is 60 paise/km
    plus a ₹15 per-passenger surcharge. Each passenger pays at least ₹5.
    """
    if isinstance(passenger_count, bool) or not isinstance(passenger_count, int):
        raise ValueError("Passenger count must be an integer from 1 to 4")
    if not 1 <= passenger_count <= 4:
        raise ValueError("Passenger count must be from 1 to 4")
    try:
        distance = Decimal(str(distance_km))
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError("Distance must be a finite, non-negative number of km") from error
    if not distance.is_finite() or distance < 0:
        raise ValueError("Distance must be a finite, non-negative number of km")

    try:
        category = (
            train_category
            if isinstance(train_category, TrainClass)
            else TrainClass(train_category)
        )
    except (TypeError, ValueError) as error:
        raise ValueError(
            "Train category must be ORDINARY, EXPRESS, or SUPERFAST"
        ) from error

    raw_fare_paise = distance * PAISE_PER_KM[category]
    if category is TrainClass.SUPERFAST:
        raw_fare_paise += SUPERFAST_SURCHARGE_PAISE
    raw_fare_paise = max(raw_fare_paise, Decimal(MINIMUM_FARE_PAISE))

    fare_per_passenger_paise = (
        (raw_fare_paise / FARE_ROUNDING_SLAB_PAISE).to_integral_value(
            rounding=ROUND_CEILING
        )
        * FARE_ROUNDING_SLAB_PAISE
    )
    return int(fare_per_passenger_paise) * passenger_count


def calculate_fare_breakdown(
    distance_km: float,
    passenger_count: int,
    train_category: TrainClass | str,
) -> FareBreakdown:
    """Return base fare, ₹5/passenger prototype convenience fee, and total in paise."""
    base_fare_paise = calculate_fare(distance_km, passenger_count, train_category)
    convenience_fee_paise = (
        PROTOTYPE_CONVENIENCE_FEE_PER_PASSENGER_PAISE * passenger_count
    )
    return FareBreakdown(
        base_fare_paise=base_fare_paise,
        convenience_fee_paise=convenience_fee_paise,
        total_fare_paise=base_fare_paise + convenience_fee_paise,
    )