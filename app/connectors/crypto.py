from cryptography.fernet import Fernet, InvalidToken

from app.config import settings

class ConnectorEncryptionError(Exception):

    """Raised when connector token encryption or decryption fails."""

def _get_cipher() -> Fernet:

    key = settings.connector_encryption_key

    if not key:

        raise ConnectorEncryptionError(

            "CONNECTOR_ENCRYPTION_KEY is not configured"

        )

    try:

        return Fernet(key.encode("utf-8"))

    except (ValueError, TypeError) as exc:

        raise ConnectorEncryptionError(

            "CONNECTOR_ENCRYPTION_KEY is invalid"

        ) from exc

def encrypt_token(token: str) -> str:

    if not token:

        raise ValueError("Token cannot be empty")

    return _get_cipher().encrypt(

        token.encode("utf-8")

    ).decode("utf-8")

def decrypt_token(encrypted_token: str) -> str:

    if not encrypted_token:

        raise ValueError("Encrypted token cannot be empty")

    try:

        return _get_cipher().decrypt(

            encrypted_token.encode("utf-8")

        ).decode("utf-8")

    except InvalidToken as exc:

        raise ConnectorEncryptionError(

            "Unable to decrypt connector token"

        ) from exc