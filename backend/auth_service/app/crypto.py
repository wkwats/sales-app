from cryptography.fernet import Fernet
from app.config import settings

# Fernet key should be a base64-encoded string (32 bytes when decoded)
# Fernet accepts the key as a string directly, no need to encode
try:
    fernet = Fernet(settings.FERNET_KEY)
except ValueError as e:
    raise ValueError(
        f"Invalid FERNET_KEY: {e}. "
        "Generate a valid key with: python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'"
    ) from e

def enc(s: str) -> str:
    return fernet.encrypt(s.encode()).decode()

def dec(s: str) -> str:
    return fernet.decrypt(s.encode()).decode()
