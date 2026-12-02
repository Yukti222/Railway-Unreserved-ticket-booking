from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Booking, BookingStatus, Station, TrainClass, TrainService
from app.schemas import (
    BookingCreateRequest,
    BookingResponseSchema,
    PaymentConfirmationRequest,
)
from app.services.crypto_signer import (
    ACTIVATION_DELAY_SEC,
    TICKET_VALIDITY_SEC,
    sign_ticket_token,
)
from app.services.graph_fare_engine import (
    calculate_distance,
    calculate_fare_breakdown,
)
from app.services.live_train_provider import LiveTrainStatusProvider
from app.services.payment_service import PaymentServiceError, payment_service
from app.services.service_guard import ServiceGuardResult, check_service_availability

router = APIRouter(prefix="/api/bookings", tags=["bookings"])

ALLOWED_TRANSITIONS = {
    BookingStatus.INITIATED: {
        BookingStatus.PAYMENT_PENDING,
        BookingStatus.BLOCKED,
        BookingStatus.FAILED,
    },
    BookingStatus.PAYMENT_PENDING: {
        BookingStatus.ISSUED,
        BookingStatus.BLOCKED,
        BookingStatus.FAILED,
        BookingStatus.REFUNDED,
    },
}


def _transition(
    booking: Booking, new_status: BookingStatus, reason: str | None = None
) -> None:
    current_status = booking.status
    if new_status not in ALLOWED_TRANSITIONS.get(current_status, set()):
        raise RuntimeError(
            f"Invalid booking state transition: {current_status} -> {new_status}"
        )
    booking.status = new_status
    booking.status_reason = reason[:500] if reason else None


def _booking_response(booking: Booking) -> BookingResponseSchema:
    return BookingResponseSchema(
        booking_id=booking.id,
        status=booking.status,
        source_station_code=booking.source_station_code,
        destination_station_code=booking.destination_station_code,
        train_number=booking.train_number,
        passenger_count=booking.passenger_count,
        train_class=booking.train_class,
        fare_amount_paise=int(booking.fare_amount * 100),
        payment_order_id=booking.payment_reference,
        payment_id=booking.payment_id,
        ticket_token=booking.qr_token,
        issued_at=booking.issued_at,
        valid_from=booking.valid_from,
        valid_until=booking.valid_until,
        status_reason=booking.status_reason,
    )


def _matches_request(booking: Booking, request: BookingCreateRequest) -> bool:
    return (
        booking.source_station_code == request.source_station_code.upper()
        and booking.destination_station_code
        == request.destination_station_code.upper()
        and booking.train_number == request.train_number
        and booking.passenger_count == request.passenger_count
        and booking.train_class == request.train_class
    )


def _get_booking_by_id(db: Session, booking_id: str) -> Booking:
    try:
        parsed_id = str(UUID(booking_id))
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Booking not found") from error
    booking = db.get(Booking, parsed_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking


def _fresh_service_guard(db: Session, train_number: str) -> ServiceGuardResult:
    return check_service_availability(
        db,
        train_number,
        provider=LiveTrainStatusProvider(),
    )


def complete_booking_payment(
    db: Session, booking: Booking, payment_id: str
) -> Booking:
    if booking.status in {
        BookingStatus.ISSUED,
        BookingStatus.BLOCKED,
        BookingStatus.FAILED,
        BookingStatus.REFUNDED,
    }:
        return booking
    if booking.status is not BookingStatus.PAYMENT_PENDING:
        raise HTTPException(
            status_code=409,
            detail=f"Booking cannot be paid while in state {booking.status.value}",
        )
    if booking.train_number is None:
        raise RuntimeError("Pending booking has no train number")

    guard_result = _fresh_service_guard(db, booking.train_number)
    booking.payment_id = payment_id
    if guard_result.blocked:
        _transition(booking, BookingStatus.BLOCKED, guard_result.reason)
        db.commit()
        db.refresh(booking)
        return booking

    issued_at = datetime.now(timezone.utc).replace(microsecond=0)
    booking.issued_at = issued_at
    booking.valid_from = issued_at + timedelta(seconds=ACTIVATION_DELAY_SEC)
    booking.valid_until = booking.valid_from + timedelta(seconds=TICKET_VALIDITY_SEC)
    booking.qr_token = sign_ticket_token(issued_at)
    _transition(booking, BookingStatus.ISSUED)
    db.commit()
    db.refresh(booking)
    return booking


@router.post(
    "",
    response_model=BookingResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    request: BookingCreateRequest,
    db: Session = Depends(get_db),
) -> BookingResponseSchema:
    normalized_source = request.source_station_code.upper()
    normalized_destination = request.destination_station_code.upper()
    existing = db.scalar(
        select(Booking).where(Booking.idempotency_key == request.idempotency_key)
    )
    if existing is not None:
        if not _matches_request(existing, request):
            raise HTTPException(
                status_code=409,
                detail="Idempotency key was already used with a different booking request",
            )
        return _booking_response(existing)

    if db.get(Station, normalized_source) is None:
        raise HTTPException(
            status_code=404, detail=f"Unknown station: {normalized_source}"
        )
    if db.get(Station, normalized_destination) is None:
        raise HTTPException(
            status_code=404, detail=f"Unknown station: {normalized_destination}"
        )
    if db.get(TrainService, request.train_number) is None:
        raise HTTPException(
            status_code=404, detail=f"Unknown train: {request.train_number}"
        )

    try:
        distance = calculate_distance(db, normalized_source, normalized_destination)
        fare = calculate_fare_breakdown(
            distance.distance_km,
            request.passenger_count,
            request.train_class,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    guard_result = _fresh_service_guard(db, request.train_number)
    booking = Booking(
        idempotency_key=request.idempotency_key,
        source_station_code=normalized_source,
        destination_station_code=normalized_destination,
        train_number=request.train_number,
        passenger_count=request.passenger_count,
        train_class=request.train_class,
        fare_amount=Decimal(fare.total_fare_paise) / Decimal(100),
        status=BookingStatus.INITIATED,
    )
    db.add(booking)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Booking).where(Booking.idempotency_key == request.idempotency_key)
        )
        if existing is None:
            raise
        if not _matches_request(existing, request):
            raise HTTPException(
                status_code=409,
                detail="Idempotency key was already used with a different booking request",
            )
        return _booking_response(existing)

    if guard_result.blocked:
        _transition(booking, BookingStatus.BLOCKED, guard_result.reason)
        db.commit()
        db.refresh(booking)
        return _booking_response(booking)

    db.commit()
    try:
        order = payment_service.create_order(
            fare.total_fare_paise,
            receipt=booking.id,
        )
    except PaymentServiceError as error:
        _transition(booking, BookingStatus.FAILED, str(error))
        db.commit()
        raise HTTPException(status_code=502, detail=str(error)) from error

    booking.payment_reference = order.order_id
    _transition(booking, BookingStatus.PAYMENT_PENDING)
    db.commit()
    db.refresh(booking)

    if order.simulated:
        simulated_payment = payment_service.create_simulated_payment(order.order_id)
        booking = complete_booking_payment(db, booking, simulated_payment.payment_id)
    return _booking_response(booking)


@router.post(
    "/{booking_id}/confirm-payment",
    response_model=BookingResponseSchema,
)
def confirm_booking_payment(
    booking_id: str,
    request: PaymentConfirmationRequest,
    db: Session = Depends(get_db),
) -> BookingResponseSchema:
    booking = _get_booking_by_id(db, booking_id)
    if booking.status in {
        BookingStatus.ISSUED,
        BookingStatus.BLOCKED,
        BookingStatus.FAILED,
        BookingStatus.REFUNDED,
    }:
        return _booking_response(booking)
    if booking.status is not BookingStatus.PAYMENT_PENDING:
        raise HTTPException(
            status_code=409,
            detail=f"Booking cannot be paid while in state {booking.status.value}",
        )
    if request.order_id != booking.payment_reference:
        raise HTTPException(
            status_code=400, detail="Payment order does not match booking"
        )
    try:
        verified = payment_service.verify_payment_signature(
            request.order_id,
            request.payment_id,
            request.signature,
        )
    except PaymentServiceError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    if not verified:
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    booking = complete_booking_payment(db, booking, request.payment_id)
    return _booking_response(booking)


@router.get("/{booking_id}", response_model=BookingResponseSchema)
def get_booking(
    booking_id: str,
    db: Session = Depends(get_db),
) -> BookingResponseSchema:
    return _booking_response(_get_booking_by_id(db, booking_id))
