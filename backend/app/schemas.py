from datetime import datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import BookingStatus, ServiceStatus, TrainClass
from app.services.graph_fare_engine import DistanceStatus


class StationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    station_code: str
    name: str
    city: str
    state: str
    latitude: float
    longitude: float


class StationTrainBoardItem(BaseModel):
    train_number: str
    name: str
    stop_order: int
    arrival_time: time | None
    departure_time: time | None
    day_offset: int
    service_status: ServiceStatus
    delay_minutes: int | None = Field(default=None, ge=0)
    status_source: str


class FareBreakdownSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    base_fare_paise: int = Field(ge=0)
    convenience_fee_paise: int = Field(ge=0)
    total_fare_paise: int = Field(ge=0)
    tariff_mode: Literal["PROTOTYPE_NO_GST"]
    convenience_fee_label: str = "Prototype convenience fee (₹5 per passenger)"
    is_prototype: Literal[True] = True
    gst_included: Literal[False] = False
    gst_label: Literal["No GST applied"] = "No GST applied"


class FareQuoteSchema(BaseModel):
    source_station_code: str
    destination_station_code: str
    distance_km: float = Field(ge=0)
    distance_status: DistanceStatus
    passenger_count: int = Field(ge=1, le=4)
    train_category: TrainClass
    fare_breakdown: FareBreakdownSchema
    train_number: str | None = None
    booking_blocked: bool = False
    block_reason: str | None = None
    service_status: ServiceStatus | None = None
    delay_minutes: int | None = Field(default=None, ge=0)
    status_source: str | None = None


class BookingCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    idempotency_key: str = Field(min_length=16, max_length=128)
    source_station_code: str = Field(min_length=1, max_length=10)
    destination_station_code: str = Field(min_length=1, max_length=10)
    train_number: str = Field(min_length=1, max_length=20)
    passenger_count: int = Field(ge=1, le=4)
    train_class: TrainClass


class PaymentConfirmationRequest(BaseModel):
    order_id: str = Field(min_length=1, max_length=120)
    payment_id: str = Field(min_length=1, max_length=120)
    signature: str = Field(min_length=1, max_length=256)


class BookingResponseSchema(BaseModel):
    booking_id: str
    status: BookingStatus
    source_station_code: str
    destination_station_code: str
    train_number: str | None
    passenger_count: int
    train_class: TrainClass
    fare_amount_paise: int
    payment_order_id: str | None
    payment_id: str | None
    ticket_token: str | None
    issued_at: datetime | None
    valid_from: datetime | None
    valid_until: datetime | None
    status_reason: str | None
