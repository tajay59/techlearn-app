from cryptography.fernet import Fernet

from config import settings

_fernet: Fernet | None = None


def validate_fernet_key() -> None:
    """Call at startup — raises RuntimeError if the key is missing or malformed."""
    key = settings.fernet_key
    if not key:
        raise RuntimeError("FERNET_KEY environment variable is not set")
    try:
        Fernet(key.encode())
    except Exception as exc:
        raise RuntimeError(f"FERNET_KEY is invalid: {exc}") from exc


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(settings.fernet_key.encode())
    return _fernet


def encrypt(plaintext: str) -> str:
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    return _get_fernet().decrypt(ciphertext.encode()).decode()
