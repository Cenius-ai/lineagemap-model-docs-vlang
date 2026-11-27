"""Password hashing and credential validation.

Passwords are stored as PBKDF2-HMAC-SHA256 with a per-user random salt and a
stored iteration count. Verification uses a constant-time comparison.
"""

import hashlib
import hmac
import re
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 260_000
SALT_BYTES = 16
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 200

# A syntactically valid hash with a fixed salt. Hashing against it when no user
# exists keeps the sign-in response time flat (no account-enumeration oracle).
_DUMMY_HASH = f"{ALGORITHM}${ITERATIONS}${'00' * SALT_BYTES}${'0' * 64}"

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_password(password: str) -> str:
    salt = secrets.token_hex(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS
    ).hex()
    return f"{ALGORITHM}${ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str | None) -> bool:
    """Return True when `password` matches the stored PBKDF2 hash."""
    if not stored:
        # Burn the same work as a real check so missing users are not faster.
        verify_password(password, _DUMMY_HASH)
        return False
    try:
        algorithm, iterations, salt, expected = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations)
        ).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest, expected)


def validate_email(email: str) -> str | None:
    """Return an error message, or None when the address is acceptable."""
    if not email:
        return "Enter your email address."
    if len(email) > 254 or not _EMAIL_RE.match(email):
        return "Enter a valid email address, for example you@example.com."
    return None


def validate_password(password: str) -> str | None:
    if not password:
        return "Enter a password."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Use at least {MIN_PASSWORD_LENGTH} characters."
    if len(password) > MAX_PASSWORD_LENGTH:
        return f"Use at most {MAX_PASSWORD_LENGTH} characters."
    return None
