import hmac
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
import jwt
import hashlib

try:
    import bcrypt
    HAS_BCRYPT = True
except ImportError:
    HAS_BCRYPT = False

logger = logging.getLogger("AuthSecurity")
_DEFAULT_DEV_SECRET = "who-eoc-emergency-tactical-secret-key-2026"

# Environment-driven JWT secrets and variables
SECRET_KEY = os.getenv("JWT_SECRET_KEY", _DEFAULT_DEV_SECRET)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


def validate_security_configuration(environment: Optional[str] = None, secret_key: Optional[str] = None) -> None:
    """Enforces strong JWT secret configuration in production environments."""
    env = (environment or os.getenv("ENVIRONMENT", "development")).strip().lower()
    active_secret = secret_key if secret_key is not None else SECRET_KEY
    is_default = active_secret == _DEFAULT_DEV_SECRET or len(active_secret) < 32
    if env in {"production", "prod"} and is_default:
        raise RuntimeError(
            "Security error: JWT_SECRET_KEY must be set to a strong >=32-char secret in production."
        )
    if is_default:
        logger.warning(
            "Using fallback/short JWT_SECRET_KEY in %s mode. Configure JWT_SECRET_KEY before deployment.",
            env,
        )


# Password Hashing and Verification
def get_password_hash(password: str) -> str:
    """
    Generates a secure salt and hashes the plain text password.
    Falls back to a secure SHA-256 scheme if bcrypt is unavailable.
    """
    if HAS_BCRYPT:
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")
    else:
        # Fallback SHA-256 with environment salt
        salt = SECRET_KEY[:16]
        return "sha256:" + hashlib.sha256((password + salt).encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain text password against the hashed database value.
    """
    if hashed_password.startswith("sha256:") and not HAS_BCRYPT:
        # Fallback verification
        salt = SECRET_KEY[:16]
        expected = "sha256:" + hashlib.sha256((plain_password + salt).encode("utf-8")).hexdigest()
        return hmac.compare_digest(expected, hashed_password)
    elif HAS_BCRYPT:
        try:
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        except Exception:
            # If bcrypt raises errors (e.g. invalid salt format), try fallback match
            salt = SECRET_KEY[:16]
            expected = "sha256:" + hashlib.sha256((plain_password + salt).encode("utf-8")).hexdigest()
            return hmac.compare_digest(expected, hashed_password)
    else:
        return False


# JWT Token Generation and Decoding
def create_access_token(subject: str, email: str, role: str, expires_delta: Optional[timedelta] = None) -> str:
    """
    Manufactures a short-lived access token carrying identity claims.
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "sub": str(subject),
        "email": email,
        "role": role,
        "exp": expire,
        "type": "access"
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    """
    Manufactures a long-lived refresh token to obtain new access credentials.
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        
    to_encode = {
        "sub": str(subject),
        "exp": expire,
        "type": "refresh"
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Safely decodes and validates a JWT token's signature and expiration.
    Returns decoded claims dict on success, None on failures.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None
