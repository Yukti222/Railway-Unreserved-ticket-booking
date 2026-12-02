from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jwt

from app.config import PRIVATE_KEY_PATH, PUBLIC_KEY_PATH

ACTIVATION_DELAY_SEC = 180
TICKET_VALIDITY_SEC = 3 * 60 * 60
MAX_TOKEN_BYTES = 450
DEFAULT_CLOCK_TOLERANCE_SEC = 120


def _resolve_key_path(configured_path: str) -> Path:
    path = Path(configured_path)
    if path.is_absolute():
        return path
    backend_root = Path(__file__).resolve().parents[2]
    return backend_root / path


def _read_key(configured_path: str) -> bytes:
    path = _resolve_key_path(configured_path)
    try:
        return path.read_bytes()
    except OSError as error:
        raise RuntimeError(f"Unable to read configured JWT key at {path}") from error


def sign_ticket_token(issued_at: datetime | None = None) -> str:
    if issued_at is None:
        issued_at = datetime.now(timezone.utc).replace(microsecond=0)
    elif issued_at.tzinfo is None:
        raise ValueError("issued_at must include a timezone")
    else:
        issued_at = issued_at.astimezone(timezone.utc)

    issued_timestamp = int(issued_at.timestamp())
    not_before = issued_timestamp + ACTIVATION_DELAY_SEC
    expires_at = not_before + TICKET_VALIDITY_SEC
    claims = {
        "iat": issued_timestamp,
        "nbf": not_before,
        "exp": expires_at,
    }

    token = jwt.encode(
        claims,
        _read_key(PRIVATE_KEY_PATH),
        algorithm="RS256",
        headers={"typ": ""},
    )
    if len(token.encode("ascii")) >= MAX_TOKEN_BYTES:
        raise RuntimeError("Signed ticket token exceeds the 450-byte size limit")
    return token


def verify_ticket_token(
    token: str,
    *,
    public_key_path: str = PUBLIC_KEY_PATH,
    leeway_seconds: int = DEFAULT_CLOCK_TOLERANCE_SEC,
) -> dict[str, Any]:
    if leeway_seconds < 0:
        raise ValueError("leeway_seconds cannot be negative")

    claims = jwt.decode(
        token,
        _read_key(public_key_path),
        algorithms=["RS256"],
        leeway=leeway_seconds,
        options={"require": ["iat", "nbf", "exp"]},
    )
    if claims["nbf"] != claims["iat"] + ACTIVATION_DELAY_SEC:
        raise jwt.InvalidTokenError("Ticket activation delay is invalid")
    if claims["exp"] != claims["nbf"] + TICKET_VALIDITY_SEC:
        raise jwt.InvalidTokenError("Ticket validity window is invalid")
    return claims
