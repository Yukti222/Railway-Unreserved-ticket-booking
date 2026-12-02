from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import ServiceStatus
from app.services.live_train_provider import (
    DEFAULT_PROVIDER,
    TrainStatusProvider,
)

BLOCKED_STATUSES = {
    ServiceStatus.CANCELLED,
    ServiceStatus.SUSPENDED,
    ServiceStatus.HEAVY_DELAY_BLOCKED,
}
MAX_ALLOWED_DELAY_MINUTES = 120


@dataclass(frozen=True)
class ServiceGuardResult:
    blocked: bool
    reason: str
    service_status: ServiceStatus | None
    delay_minutes: int | None
    status_source: str | None


def check_service_availability(
    session: Session,
    train_number: str,
    provider: TrainStatusProvider | None = None,
) -> ServiceGuardResult:
    """Check before ticket initiation and again before ticket issuance."""
    effective_provider = provider if provider is not None else DEFAULT_PROVIDER
    snapshot = effective_provider.get_status(session, train_number)
    if snapshot is None:
        return ServiceGuardResult(
            blocked=True,
            reason=(
                f"No service status is available for train {train_number}; "
                "booking is blocked."
            ),
            service_status=None,
            delay_minutes=None,
            status_source=None,
        )

    if snapshot.service_status in BLOCKED_STATUSES:
        return ServiceGuardResult(
            blocked=True,
            reason=(
                f"Train {train_number} has status {snapshot.service_status.value}; "
                "ticket booking is blocked."
            ),
            service_status=snapshot.service_status,
            delay_minutes=snapshot.delay_minutes,
            status_source=snapshot.source,
        )

    if (
        snapshot.delay_minutes is not None
        and snapshot.delay_minutes >= MAX_ALLOWED_DELAY_MINUTES
    ):
        return ServiceGuardResult(
            blocked=True,
            reason=(
                f"Train {train_number} is delayed by {snapshot.delay_minutes} minutes; "
                f"delays of {MAX_ALLOWED_DELAY_MINUTES} minutes or more block booking."
            ),
            service_status=snapshot.service_status,
            delay_minutes=snapshot.delay_minutes,
            status_source=snapshot.source,
        )

    if snapshot.delay_minutes is None:
        detail = f"status {snapshot.service_status.value}"
    else:
        detail = (
            f"status {snapshot.service_status.value} and "
            f"{snapshot.delay_minutes} minutes delay"
        )
    return ServiceGuardResult(
        blocked=False,
        reason=f"Train {train_number} is available for booking ({detail}).",
        service_status=snapshot.service_status,
        delay_minutes=snapshot.delay_minutes,
        status_source=snapshot.source,
    )
