"""S-5 unit tests: Argon2id hashing, tokens, password policy (FR-003)."""

from app.core.errors import AppError
from app.core.security import (
    hash_password,
    hash_token,
    validate_password_policy,
    verify_password,
)


def test_argon2id_hash_and_verify() -> None:
    hashed = hash_password("CorrectHorseBattery1!")
    assert hashed.startswith("$argon2id$")
    assert verify_password(hashed, "CorrectHorseBattery1!") is True
    assert verify_password(hashed, "wrong") is False
    assert verify_password("not-a-hash", "x") is False


def test_token_hash_is_deterministic_sha256() -> None:
    raw = "token-123"
    assert hash_token(raw) == hash_token(raw)
    assert hash_token(raw) != raw
    assert len(hash_token(raw)) == 64


def test_password_policy_min_length_placeholder() -> None:
    validate_password_policy("CorrectHorseBattery1!")
    try:
        validate_password_policy("short")
    except AppError as exc:
        assert exc.code == "WEAK_PASSWORD"
    else:  # pragma: no cover
        raise AssertionError("short password must be rejected")
