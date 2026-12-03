"""Fernet helpers for field-level encryption (NFR-02)."""

import os
from functools import lru_cache

from cryptography.fernet import Fernet

ENV_VAR = "FIELD_ENCRYPTION_KEY"


@lru_cache(maxsize=4)
def _fernet_for(key: str) -> Fernet:
    return Fernet(key.encode())


def get_fernet() -> Fernet:
    key = os.environ.get(ENV_VAR)
    if not key:
        raise RuntimeError(
            f"{ENV_VAR} is not set. Generate one with: "
            'python -c "from cryptography.fernet import Fernet; '
            'print(Fernet.generate_key().decode())"'
        )
    return _fernet_for(key)


def encrypt(plaintext: str) -> str:
    return get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    """Raises cryptography.fernet.InvalidToken on a wrong key or corrupt data."""
    return get_fernet().decrypt(token.encode("ascii")).decode("utf-8")
