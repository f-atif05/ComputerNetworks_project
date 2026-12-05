"""Fernet encryption for the sensitive contact field (encrypted at rest)."""
from cryptography.fernet import Fernet

from app.config import FERNET_KEY

_fernet = Fernet(FERNET_KEY.encode())


def encrypt(plain: str) -> str:
    return _fernet.encrypt(plain.encode()).decode()


def decrypt(token: str) -> str:
    return _fernet.decrypt(token.encode()).decode()