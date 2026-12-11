"""Parollarni hash qilish (pwdlib[argon2]) va JWT tokenlar (PyJWT) moduli."""

from datetime import timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.time import get_utc_now

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Ochiq parolni Argon2 algoritmi bilan hash qiladi."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Ochiq parol saqlangan hash ga mos kelishini tekshiradi."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(user_id: int) -> str:
    """Foydalanuvchi uchun qisqa muddatli JWT access token yaratadi."""
    expire = get_utc_now() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """Foydalanuvchi uchun uzoq muddatli JWT refresh token yaratadi."""
    expire = get_utc_now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str, expected_type: str) -> int:
    """JWT tokenni dekodlaydi, turini (`access`/`refresh`) tekshiradi va user_id qaytaradi."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.PyJWTError as exc:
        raise ValueError("Yaroqsiz yoki muddati o‘tgan token.") from exc

    token_type = payload.get("type")
    sub = payload.get("sub")
    if token_type != expected_type or not isinstance(sub, str):
        raise ValueError("Token turi noto‘g‘ri.")

    try:
        return int(sub)
    except ValueError as exc:
        raise ValueError("Token ichidagi foydalanuvchi identifikatori noto‘g‘ri.") from exc
