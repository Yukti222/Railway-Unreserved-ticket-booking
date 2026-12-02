from datetime import datetime, time
from decimal import Decimal
from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SqlEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ServiceStatus(str, Enum):
    ON_TIME = "ON_TIME"
    DELAYED = "DELAYED"
    HEAVY_DELAY_BLOCKED = "HEAVY_DELAY_BLOCKED"
    CANCELLED = "CANCELLED"
    SUSPENDED = "SUSPENDED"


class BookingStatus(str, Enum):
    INITIATED = "INITIATED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    ISSUED = "ISSUED"
    BLOCKED = "BLOCKED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class TrainClass(str, Enum):
    ORDINARY = "ORDINARY"
    EXPRESS = "EXPRESS"
    SUPERFAST = "SUPERFAST"


def _enum_column(enum_type: type[Enum], name: str) -> SqlEnum:
    return SqlEnum(
        enum_type,
        name=name,
        native_enum=False,
        values_callable=lambda members: [member.value for member in members],
    )


class Station(Base):
    __tablename__ = "stations"

    station_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)


class StationEdge(Base):
    __tablename__ = "station_edges"
    __table_args__ = (
        UniqueConstraint(
            "source_station_code",
            "destination_station_code",
            name="uq_station_edge_direction",
        ),
        Index(
            "ix_station_edges_destination_source",
            "destination_station_code",
            "source_station_code",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.station_code"), nullable=False, index=True
    )
    destination_station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.station_code"), nullable=False, index=True
    )
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)


class TrainService(Base):
    __tablename__ = "train_services"

    train_number: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    service_status: Mapped[ServiceStatus] = mapped_column(
        _enum_column(ServiceStatus, "service_status"),
        nullable=False,
        default=ServiceStatus.ON_TIME,
        index=True,
    )
    status_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    stops: Mapped[list["TrainStop"]] = relationship(
        back_populates="train_service", cascade="all, delete-orphan"
    )


class TrainStop(Base):
    __tablename__ = "train_stops"
    __table_args__ = (
        UniqueConstraint("train_number", "stop_order", name="uq_train_stop_order"),
        Index("ix_train_stops_station_train", "station_code", "train_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    train_number: Mapped[str] = mapped_column(
        ForeignKey("train_services.train_number"), nullable=False, index=True
    )
    station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.station_code"), nullable=False, index=True
    )
    stop_order: Mapped[int] = mapped_column(Integer, nullable=False)
    arrival_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    departure_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    day_offset: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    train_service: Mapped[TrainService] = relationship(back_populates="stops")


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "passenger_count BETWEEN 1 AND 4", name="ck_booking_passenger_count"
        ),
        Index("ix_bookings_status_created_at", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(128), nullable=False, unique=True, index=True
    )
    source_station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.station_code"), nullable=False, index=True
    )
    destination_station_code: Mapped[str] = mapped_column(
        ForeignKey("stations.station_code"), nullable=False, index=True
    )
    train_number: Mapped[str | None] = mapped_column(
        ForeignKey("train_services.train_number"), nullable=True, index=True
    )
    passenger_count: Mapped[int] = mapped_column(Integer, nullable=False)
    train_class: Mapped[TrainClass] = mapped_column(
        _enum_column(TrainClass, "train_class"), nullable=False
    )
    fare_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[BookingStatus] = mapped_column(
        _enum_column(BookingStatus, "booking_status"),
        nullable=False,
        default=BookingStatus.INITIATED,
        index=True,
    )
    payment_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    payment_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    qr_token: Mapped[str | None] = mapped_column(String, nullable=True)
    issued_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    valid_from: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
