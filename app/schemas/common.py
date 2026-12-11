"""Umumiy sahifalash (`Page[T]`) va yagona biznes xato (`ErrorResponse`) sxemalari."""

import math
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Barcha sahifalanadigan ro‘yxatlar uchun yagona pagination javob sxemasi (§11.7)."""

    items: list[T] = Field(description="Joriy sahifadagi elementlar ro‘yxati.")
    total: int = Field(description="Filtrga mos jami yozuvlar soni.")
    page: int = Field(description="Joriy sahifa raqami.")
    size: int = Field(description="Sahifa hajmi.")
    pages: int = Field(description="Umumiy sahifalar soni.")

    @classmethod
    def create(cls, items: list[T], total: int, page: int, size: int) -> "Page[T]":
        """Elementlar va umumiy son asosida `Page[T]` obyektini yasaydi."""
        pages = math.ceil(total / size) if total > 0 else 0
        return cls(items=items, total=total, page=page, size=size, pages=pages)


class ErrorResponse(BaseModel):
    """Biznes xatolar uchun yagona JSON javob formati (§13.2)."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "detail": "Bu vaqt allaqachon band qilingan.",
                    "code": "slot_not_available",
                }
            ]
        }
    )

    detail: str
    code: str
