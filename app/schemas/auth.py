"""Autentifikatsiya (JWT token) Pydantic v2 sxemalari."""

from pydantic import BaseModel, ConfigDict, Field


class TokenResponse(BaseModel):
    """Login (`POST /api/v1/auth/login`) javob sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "token_type": "bearer",
                }
            ]
        }
    )

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Tokenni yangilash (`POST /api/v1/auth/refresh`) kirish sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                }
            ]
        }
    )

    refresh_token: str = Field(min_length=1)


class AccessTokenResponse(BaseModel):
    """Yangilangan access token (`POST /api/v1/auth/refresh`) javob sxemasi."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "token_type": "bearer",
                }
            ]
        }
    )

    access_token: str
    token_type: str = "bearer"
