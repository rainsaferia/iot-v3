import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet

from app.core.config import settings


def _get_fernet() -> Fernet:
    digest = hashlib.sha256(settings.encryption_key.encode("utf-8")).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_secret(data: dict[str, Any]) -> bytes:
    """Encrypt a secret dictionary as UTF-8 JSON bytes using Fernet."""
    payload = json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _get_fernet().encrypt(payload)


def decrypt_secret(token: bytes) -> dict[str, Any]:
    """Decrypt Fernet-encrypted bytes back into a secret dictionary."""
    raw = _get_fernet().decrypt(token)
    return json.loads(raw.decode("utf-8"))
