import os

from cryptography.fernet import Fernet


def _get_cipher() -> Fernet:
    """Retrieve encryption key from environment or raise an error."""
    key = os.getenv("TEIN_VAULT_KEY")
    if not key:
        raise ValueError("TEIN_VAULT_KEY environment variable is not set")
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(plain_text: str) -> str:
    """Encrypt a plaintext string and return base64-encoded ciphertext."""
    if not plain_text:
        return ""
    cipher = _get_cipher()
    encrypted_bytes = cipher.encrypt(plain_text.encode("utf-8"))
    return encrypted_bytes.decode("utf-8")


def decrypt(cipher_text: str) -> str:
    """Decrypt a base64-encoded ciphertext string and return plaintext."""
    if not cipher_text:
        return ""
    cipher = _get_cipher()
    decrypted_bytes = cipher.decrypt(cipher_text.encode("utf-8"))
    return decrypted_bytes.decode("utf-8")
