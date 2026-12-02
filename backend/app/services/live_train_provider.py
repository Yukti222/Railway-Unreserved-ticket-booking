import json
import logging
import os
from dataclasses import dataclass
from time import monotonic
from typing import Callable, Protocol
from http.client import HTTPException
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from app.models import ServiceStatus, TrainService

logger = logging.getLogger(__name__)
DEFAULT_CACHE_TTL_SEC = 90
LIVE_REQUEST_TIMEOUT_SEC = 5


@dataclass(frozen=True)
class TrainStatusSnapshot:
    train_number: str
    service_status: ServiceStatus
    delay_minutes: int | None
    source: str


class TrainStatusProvider(Protocol):
    def get_status(
        self, session: Session, train_number: str
    ) -> TrainStatusSnapshot | None:
        ...


@dataclass(frozen=True)
class _CacheEntry:
    snapshot: TrainStatusSnapshot
    expires_at: float


def _read_boolean_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean value")


def _read_ttl_env() -> int:
    value = os.getenv("LIVE_RAIL_CACHE_TTL_SEC")
    if value is None:
        return DEFAULT_CACHE_TTL_SEC
    try:
        ttl = int(value)
    except ValueError as error:
        raise ValueError("LIVE_RAIL_CACHE_TTL_SEC must be a positive integer") from error
    if ttl <= 0:
        raise ValueError("LIVE_RAIL_CACHE_TTL_SEC must be a positive integer")
    return ttl


class LiveTrainStatusProvider:
    def __init__(
        self,
        *,
        cache_ttl_sec: int | None = None,
        simulate_live_trains: bool | None = None,
        api_url: str | None = None,
        api_key: str | None = None,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        ttl = _read_ttl_env() if cache_ttl_sec is None else cache_ttl_sec
        if isinstance(ttl, bool) or not isinstance(ttl, int) or ttl <= 0:
            raise ValueError("cache_ttl_sec must be a positive integer")
        self._cache_ttl_sec = ttl
        self._simulate_live_trains = (
            _read_boolean_env("SIMULATE_LIVE_TRAINS", True)
            if simulate_live_trains is None
            else simulate_live_trains
        )
        self._api_url = (
            os.getenv("LIVE_RAIL_API_URL", "") if api_url is None else api_url
        ).strip().rstrip("/")
        self._api_key = (
            os.getenv("LIVE_RAIL_API_KEY", "") if api_key is None else api_key
        )
        self._clock = clock
        self._cache: dict[str, _CacheEntry] = {}

    def get_status(
        self, session: Session, train_number: str
    ) -> TrainStatusSnapshot | None:
        if not train_number.strip():
            raise ValueError("train_number cannot be empty")

        now = self._clock()
        cached = self._cache.get(train_number)
        if cached is not None:
            if cached.expires_at > now:
                return cached.snapshot
            del self._cache[train_number]

        if not self._simulate_live_trains and self._api_url:
            try:
                snapshot = self._fetch_external_status(train_number)
            except (
                URLError,
                HTTPException,
                TimeoutError,
                OSError,
                json.JSONDecodeError,
                UnicodeDecodeError,
                ValueError,
            ) as error:
                logger.warning(
                    "Live status lookup failed for %s; falling back to local data: %s",
                    train_number,
                    error,
                )
            else:
                self._cache_snapshot(train_number, snapshot, now)
                return snapshot

        snapshot = self._read_local_status(session, train_number)
        if snapshot is not None:
            self._cache_snapshot(train_number, snapshot, now)
        return snapshot

    def _fetch_external_status(self, train_number: str) -> TrainStatusSnapshot:
        url = f"{self._api_url}/trains/{quote(train_number, safe='')}/status"
        headers = {"Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        request = Request(url, headers=headers)
        with urlopen(request, timeout=LIVE_REQUEST_TIMEOUT_SEC) as response:
            payload = json.loads(response.read())
        if not isinstance(payload, dict):
            raise ValueError("Live status response must be a JSON object")

        response_train_number = payload.get("train_number", train_number)
        if response_train_number != train_number:
            raise ValueError("Live status response train_number did not match request")

        try:
            status = ServiceStatus(payload["service_status"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                "Live status response has an invalid service_status"
            ) from error

        delay_minutes = payload.get("delay_minutes")
        if delay_minutes is not None and (
            isinstance(delay_minutes, bool)
            or not isinstance(delay_minutes, int)
            or delay_minutes < 0
        ):
            raise ValueError("Live status delay_minutes must be a non-negative integer")

        return TrainStatusSnapshot(
            train_number=train_number,
            service_status=status,
            delay_minutes=delay_minutes,
            source="live_api",
        )

    @staticmethod
    def _read_local_status(
        session: Session, train_number: str
    ) -> TrainStatusSnapshot | None:
        train = session.get(TrainService, train_number)
        if train is None:
            return None
        return TrainStatusSnapshot(
            train_number=train.train_number,
            service_status=train.service_status,
            delay_minutes=None,
            source="local_database",
        )

    def _cache_snapshot(
        self, train_number: str, snapshot: TrainStatusSnapshot, now: float
    ) -> None:
        self._cache[train_number] = _CacheEntry(
            snapshot=snapshot,
            expires_at=now + self._cache_ttl_sec,
        )


DEFAULT_PROVIDER = LiveTrainStatusProvider()


def get_effective_train_status(
    session: Session, train_number: str
) -> TrainStatusSnapshot | None:
    return DEFAULT_PROVIDER.get_status(session, train_number)
