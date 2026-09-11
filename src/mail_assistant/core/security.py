"""Security utilities — token encryption, content sanitization.

Token encryption uses Fernet symmetric encryption (AES-128-CBC with HMAC).
The encryption key must be provided via ENCRYPTION_KEY environment variable.
"""

import base64
import hashlib
import re

from cryptography.fernet import Fernet, InvalidToken

from mail_assistant.config import get_settings


class EncryptionError(Exception):
    """Raised when encryption/decryption operations fail."""


_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    """Get or create the Fernet cipher singleton.

    If no encryption key is configured, generates a deterministic
    warning key (for development only).
    """
    global _fernet
    if _fernet is None:
        settings = get_settings()
        if settings.encryption_key:
            key = settings.encryption_key.get_secret_value()
        else:
            # Development fallback — NOT SAFE FOR PRODUCTION
            # Generates a deterministic key from a known seed
            import warnings

            warnings.warn(
                "ENCRYPTION_KEY not set. Using development-only encryption key. "
                "Set ENCRYPTION_KEY in .env for production use.",
                RuntimeWarning,
                stacklevel=2,
            )
            seed = b"mail-assistant-dev-key-not-for-production"
            key = base64.urlsafe_b64encode(hashlib.sha256(seed).digest())
            key = key.decode()

        # Validate key format
        try:
            _fernet = Fernet(key.encode() if isinstance(key, str) else key)
        except (ValueError, Exception) as e:
            raise EncryptionError(
                "Invalid ENCRYPTION_KEY. Generate one with: "
                'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
            ) from e
    return _fernet


def encrypt_token(plaintext: str) -> str:
    """Encrypt a token (OAuth refresh token, etc.) for storage.

    Args:
        plaintext: The token value to encrypt.

    Returns:
        Base64-encoded encrypted string safe for database storage.
    """
    f = _get_fernet()
    encrypted = f.encrypt(plaintext.encode("utf-8"))
    return encrypted.decode("utf-8")


def decrypt_token(ciphertext: str) -> str:
    """Decrypt a stored token.

    Args:
        ciphertext: The encrypted token from storage.

    Returns:
        Original plaintext token.

    Raises:
        EncryptionError: If decryption fails (wrong key, corrupted data).
    """
    f = _get_fernet()
    try:
        decrypted = f.decrypt(ciphertext.encode("utf-8"))
        return decrypted.decode("utf-8")
    except InvalidToken as e:
        raise EncryptionError(
            "Failed to decrypt token. The encryption key may have changed."
        ) from e


def sanitize_text_for_llm(text: str, max_length: int = 8000) -> str:
    """Sanitize email text content before sending to LLM.

    Strips HTML, control characters, excessive whitespace,
    and truncates to prevent token budget overruns.

    Args:
        text: Raw email text content.
        max_length: Maximum character length after sanitization.

    Returns:
        Cleaned text safe for LLM input.
    """
    if not text:
        return ""

    # Strip any residual HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Remove HTML entities
    text = re.sub(r"&[a-zA-Z]+;", " ", text)
    text = re.sub(r"&#\d+;", " ", text)

    # Remove control characters except newlines and tabs
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # Collapse excessive whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove common email signatures and footers
    # (heuristic — look for common separators)
    signature_patterns = [
        r"\n--\s*\n.*",  # -- signature separator
        r"\nSent from my (?:iPhone|iPad|Galaxy|Android|Outlook).*",
        r"\nGet Outlook for .*",
    ]
    for pattern in signature_patterns:
        text = re.sub(pattern, "", text, flags=re.DOTALL | re.IGNORECASE)

    # Truncate quoted reply chains (keep first level only)
    lines = text.split("\n")
    cleaned_lines = []
    quote_depth = 0
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith(">"):
            current_depth = len(stripped) - len(stripped.lstrip(">"))
            if current_depth <= 1:
                quote_depth = 1
                cleaned_lines.append(line)
            elif quote_depth < 2:
                # First deeply-nested quote — add truncation marker
                cleaned_lines.append("[...quoted content truncated...]")
                quote_depth = 2
            # Skip deeper quotes
        else:
            quote_depth = 0
            cleaned_lines.append(line)

    text = "\n".join(cleaned_lines)

    # Final trim
    text = text.strip()
    if len(text) > max_length:
        text = text[:max_length] + "\n[...content truncated...]"

    return text
