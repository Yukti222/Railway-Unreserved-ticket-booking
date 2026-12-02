import base64
import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from uuid import uuid4
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.config import (
    RAZORPAY_KEY_ID,
    RAZORPAY_KEY_SECRET,
    RAZORPAY_WEBHOOK_SECRET,
    SIMULATE_PAYMENTS,
)

logger = logging.getLogger(__name__)
RAZORPAY_ORDERS_URL = "https://api.razorpay.com/v1/orders"
RAZORPAY_REQUEST_TIMEOUT_SEC = 10


class PaymentServiceError(RuntimeError):
    pass


@dataclass(frozen=True)
class PaymentOrder:
    order_id: str
    amount_paise: int
    currency: str
    simulated: bool


@dataclass(frozen=True)
class SimulatedPayment:
    payment_id: str


class PaymentService:
    def __init__(
        self,
        *,
        simulate_payments: bool = SIMULATE_PAYMENTS,
        key_id: str = RAZORPAY_KEY_ID,
        key_secret: str = RAZORPAY_KEY_SECRET,
        webhook_secret: str = RAZORPAY_WEBHOOK_SECRET,
    ) -> None:
        self.simulate_payments = simulate_payments
        self._key_id = key_id
        self._key_secret = key_secret
        self._webhook_secret = webhook_secret

    def create_order(self, amount_paise: int, receipt: str) -> PaymentOrder:
        if (
            isinstance(amount_paise, bool)
            or not isinstance(amount_paise, int)
            or amount_paise <= 0
        ):
            raise ValueError("amount_paise must be a positive integer")
        if not receipt or len(receipt) > 40:
            raise ValueError("Razorpay receipt must contain 1 to 40 characters")

        if self.simulate_payments:
            return PaymentOrder(
                order_id=f"sim_{uuid4().hex}",
                amount_paise=amount_paise,
                currency="INR",
                simulated=True,
            )

        key_id, key_secret = self._require_test_credentials()
        auth = base64.b64encode(f"{key_id}:{key_secret}".encode("utf-8")).decode(
            "ascii"
        )
        body = json.dumps(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
            }
        ).encode("utf-8")
        request = Request(
            RAZORPAY_ORDERS_URL,
            data=body,
            headers={
                "Authorization": f"Basic {auth}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=RAZORPAY_REQUEST_TIMEOUT_SEC) as response:
                payload = json.loads(response.read())
        except HTTPError as error:
            logger.warning("Razorpay order creation failed with HTTP %s", error.code)
            raise PaymentServiceError(
                f"Razorpay order creation failed with HTTP {error.code}"
            ) from error
        except (
            URLError,
            TimeoutError,
            OSError,
            json.JSONDecodeError,
            UnicodeDecodeError,
        ) as error:
            logger.warning("Razorpay order creation failed: %s", error)
            raise PaymentServiceError("Razorpay order service is unavailable") from error

        if not isinstance(payload, dict):
            raise PaymentServiceError("Razorpay returned an invalid order response")
        order_id = payload.get("id")
        if (
            not isinstance(order_id, str)
            or payload.get("amount") != amount_paise
            or payload.get("currency") != "INR"
        ):
            raise PaymentServiceError("Razorpay returned mismatched order details")

        return PaymentOrder(
            order_id=order_id,
            amount_paise=amount_paise,
            currency="INR",
            simulated=False,
        )

    def create_simulated_payment(self, order_id: str) -> SimulatedPayment:
        if not self.simulate_payments or not order_id.startswith("sim_"):
            raise PaymentServiceError(
                "Simulated payment is not available for this order"
            )
        return SimulatedPayment(payment_id=f"sim_pay_{uuid4().hex}")

    def verify_payment_signature(
        self, order_id: str, payment_id: str, signature: str
    ) -> bool:
        if not order_id or not payment_id or not signature:
            return False
        if self.simulate_payments:
            return False
        _, key_secret = self._require_test_credentials()
        signed_payload = f"{order_id}|{payment_id}".encode("utf-8")
        expected = hmac.new(key_secret.encode("utf-8"), signed_payload, hashlib.sha256)
        return hmac.compare_digest(expected.hexdigest(), signature)

    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool:
        if not signature:
            return False
        if not self._webhook_secret:
            raise PaymentServiceError("RAZORPAY_WEBHOOK_SECRET is not configured")
        expected = hmac.new(
            self._webhook_secret.encode("utf-8"), raw_body, hashlib.sha256
        )
        return hmac.compare_digest(expected.hexdigest(), signature)

    def _require_test_credentials(self) -> tuple[str, str]:
        if not self._key_id or not self._key_secret:
            raise PaymentServiceError("Razorpay Test credentials are not configured")
        if not self._key_id.startswith("rzp_test_"):
            raise PaymentServiceError(
                "Only Razorpay Test Mode credentials are supported"
            )
        return self._key_id, self._key_secret


payment_service = PaymentService()
