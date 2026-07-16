import base64
import hashlib
import hmac
import secrets

from app.core.config import Settings


def generate_api_key(prefix: str = "ak") -> str:
    return f"{prefix}_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str, settings: Settings) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        api_key.encode("utf-8"),
        salt + settings.api_key_secret.encode("utf-8"),
        settings.api_key_hash_iterations,
    )
    return f"pbkdf2_sha256${settings.api_key_hash_iterations}${_b64(salt)}${_b64(digest)}"


def verify_api_key(api_key: str, stored_hash: str, settings: Settings) -> bool:
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored_hash.split("$", 3)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False

    salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
    expected = base64.urlsafe_b64decode(digest_b64.encode("ascii"))
    actual = hashlib.pbkdf2_hmac(
        "sha256",
        api_key.encode("utf-8"),
        salt + settings.api_key_secret.encode("utf-8"),
        int(iterations),
    )
    return hmac.compare_digest(actual, expected)


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii")
