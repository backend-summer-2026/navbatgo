"""FastAPI autentifikatsiya va rollar bo‘yicha ruxsat dependency’lari."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import BusinessError
from app.core.security import decode_token
from app.models.provider import ServiceProvider
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """JWT access tokenni tekshiradi va faol foydalanuvchini qaytaradi. Aks holda 401."""
    unauthorized_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Avtorizatsiya talab qilinadi.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = decode_token(token, expected_type="access")
    except ValueError as exc:
        raise unauthorized_exc from exc

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise unauthorized_exc
    return user


def require_role(*roles: UserRole) -> Callable[[User], User]:
    """Foydalanuvchi roli ruxsat etilgan rollar ichida ekanini tekshiruvchi dependency yaratadi."""

    def checker(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bu amal uchun ruxsat yo‘q.",
            )
        return user

    return checker


def get_current_provider(
    user: Annotated[User, Depends(require_role(UserRole.PROVIDER))],
    db: Annotated[Session, Depends(get_db)],
) -> ServiceProvider:
    """Joriy provider profilini qaytaradi. Profil bo‘lmasa 400 `profile_required` (BR-17)."""
    provider = db.scalar(select(ServiceProvider).where(ServiceProvider.user_id == user.id))
    if provider is None:
        raise BusinessError(
            code="profile_required",
            message="Avval provider profilini yarating.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return provider
