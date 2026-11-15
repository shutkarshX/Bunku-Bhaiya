"""Cryptographic utilities for securely encrypting and decrypting student portal credentials in session cookies."""

import base64
import hashlib
from cryptography.fernet import Fernet
from flask import current_app


def _get_fernet():
    try:
        secret = current_app.secret_key
    except Exception:
        secret = None
    if not secret or secret == "bunkmaster-local-dev-secret-key-replace-in-production":
        secret = os.environ.get("SECRET_KEY")
    if not secret or secret == "bunkmaster-local-dev-secret-key-replace-in-production":
        secret = "tein-production-secure-session-key-v2-niet-portal-auth-2026"
    if isinstance(secret, str):
        secret_bytes = secret.encode("utf-8")
    else:
        secret_bytes = bytes(secret or b"tein-default-secret-key-32-bytes!!")
    key_bytes = hashlib.sha256(secret_bytes).digest()
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


def encrypt_credential(plaintext: str) -> str:
    """Encrypt a plaintext credential using a key derived from Flask secret_key."""
    if not plaintext:
        return ""
    try:
        f = _get_fernet()
        return f.encrypt(plaintext.encode("utf-8")).decode("utf-8")
    except Exception as e:
        print(f"[CRYPTO] Encryption error: {e}", flush=True)
        return ""


def decrypt_credential(ciphertext: str) -> str:
    """Decrypt a ciphertext credential using the key derived from Flask secret_key."""
    if not ciphertext:
        return ""
    try:
        f = _get_fernet()
        return f.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except Exception as e:
        print(f"[CRYPTO] Decryption error: {e}", flush=True)
        return ""
