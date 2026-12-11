"""Autentifikatsiya va joriy foydalanuvchi profili (`/api/v1/auth`) endpointlari."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import AccessTokenResponse, RefreshRequest, TokenResponse
from app.schemas.user import UserCreate, UserRead, UserUpdate

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserRead,
    summary="Ro‘yxatdan o‘tish",
    description="Yangi mijoz (`client`) yoki xizmat ko‘rsatuvchi (`provider`) yaratadi.",
    responses={
        409: {"description": "Bu email allaqachon ro‘yxatdan o‘tgan."},
        422: {"description": "Kirish ma’lumotlari validatsiyadan o‘tmadi."},
    },
)
def register(
    data: UserCreate,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Yangi foydalanuvchini ro‘yxatdan o‘tkazadi."""
    existing = db.scalar(select(User).where(User.email == data.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu email allaqachon ro‘yxatdan o‘tgan.",
        )

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        phone_number=data.phone_number,
        role=data.role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu email allaqachon ro‘yxatdan o‘tgan.",
        ) from exc
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Tizimga kirish",
    description="Email (`username`) va parol orqali JWT `access_token` va `refresh_token` qaytaradi.",
    responses={
        401: {"description": "Email yoki parol noto‘g‘ri."},
    },
)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Email va parolni tekshirib JWT tokenlar juftini qaytaradi."""
    email = form_data.username.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if (
        user is None
        or not user.is_active
        or not verify_password(form_data.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email yoki parol noto‘g‘ri.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post(
    "/refresh",
    response_model=AccessTokenResponse,
    summary="Access tokenni yangilash",
    description="Yaroqli `refresh_token` orqali yangi `access_token` beradi.",
    responses={
        401: {"description": "Refresh token yaroqsiz yoki muddati o‘tgan."},
    },
)
def refresh_token(
    data: RefreshRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AccessTokenResponse:
    """Refresh tokenni tekshiradi va yangi access token yaratadi."""
    unauthorized_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token yaroqsiz yoki muddati o‘tgan.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = decode_token(data.refresh_token, expected_type="refresh")
    except ValueError as exc:
        raise unauthorized_exc from exc

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise unauthorized_exc

    return AccessTokenResponse(access_token=create_access_token(user.id))


@router.get(
    "/me",
    response_model=UserRead,
    summary="Joriy foydalanuvchi profili",
    description="Login qilgan foydalanuvchining o‘z ma’lumotlarini qaytaradi.",
    responses={
        401: {"description": "Avtorizatsiya talab qilinadi."},
    },
)
def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """Joriy avtorizatsiyadan o‘tgan foydalanuvchini qaytaradi."""
    return current_user


@router.patch(
    "/me",
    response_model=UserRead,
    summary="Profilni tahrirlash",
    description="Faqat ism-familiya (`full_name`) va telefon raqamini (`phone_number`) yangilaydi.",
    responses={
        401: {"description": "Avtorizatsiya talab qilinadi."},
        422: {"description": "Ruxsat etilmagan maydon yoki validatsiya xatosi."},
    },
)
def update_me(
    data: UserUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Joriy foydalanuvchining ism va telefon raqamini yangilaydi."""
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user
