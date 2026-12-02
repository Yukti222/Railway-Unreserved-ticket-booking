import json

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Booking
from app.routes.bookings import complete_booking_payment
from app.services.payment_service import PaymentServiceError, payment_service

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/razorpay")
async def razorpay_webhook(
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    raw_body = await request.body()
    signature = request.headers.get("x-razorpay-signature", "")
    try:
        signature_valid = payment_service.verify_webhook_signature(
            raw_body, signature
        )
    except PaymentServiceError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    if not signature_valid:
        raise HTTPException(
            status_code=400, detail="Invalid Razorpay webhook signature"
        )

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise HTTPException(
            status_code=400, detail="Invalid webhook JSON body"
        ) from error
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=400, detail="Webhook body must be a JSON object"
        )

    event_type = payload.get("event")
    if event_type != "payment.captured":
        return {"status": "ignored"}

    try:
        payment_entity = payload["payload"]["payment"]["entity"]
        order_id = payment_entity["order_id"]
        payment_id = payment_entity["id"]
    except (KeyError, TypeError) as error:
        raise HTTPException(
            status_code=400, detail="Webhook is missing captured payment details"
        ) from error
    if not isinstance(order_id, str) or not isinstance(payment_id, str):
        raise HTTPException(status_code=400, detail="Invalid captured payment details")

    booking = db.scalar(
        select(Booking).where(Booking.payment_reference == order_id)
    )
    if booking is None:
        return {"status": "ignored"}

    complete_booking_payment(db, booking, payment_id)
    return {"status": "processed"}
