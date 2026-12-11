"""Ochiq katalog (`/api/v1/providers`) endpointlari."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.provider import ProviderCategory, ServiceProvider
from app.models.service import Service
from app.models.time_slot import TimeSlot
from app.schemas.common import ErrorResponse, Page
from app.schemas.provider import ProviderRead
from app.schemas.service import ServiceRead
from app.schemas.time_slot import PublicTimeSlotRead
from app.services import provider_service, slot_service

router = APIRouter(prefix="/providers", tags=["Catalog"])


@router.get(
    "",
    response_model=Page[ProviderRead],
    summary="Faol xizmat ko‘rsatuvchilar ro‘yxati",
    description="Faqat faol (`is_active=True`) provider’larni kategoriya, qidiruv va sahifalash bilan qaytaradi.",
)
def list_providers(
    db: Annotated[Session, Depends(get_db)],
    category: Annotated[
        ProviderCategory | None,
        Query(description="Kategoriya bo‘yicha filtr (`barbershop`, `repair`, `tutor`, `other`)."),
    ] = None,
    search: Annotated[
        str | None,
        Query(max_length=100, description="Biznes nomi, tavsifi yoki manzili bo‘yicha qidiruv."),
    ] = None,
    page: Annotated[int, Query(ge=1, description="Sahifa raqami (1 dan boshlanadi).")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Bitta sahifadagi yozuvlar soni (1–100).")] = 20,
) -> Page[ProviderRead]:
    """Ochiq katalogdagi faol provider’lar ro‘yxatini sahifalab qaytaradi."""
    items, total = provider_service.list_public_providers(
        db,
        category=category,
        search=search,
        page=page,
        size=size,
    )
    return Page.create(
        items=[ProviderRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{provider_id}",
    response_model=ProviderRead,
    summary="Provider haqida batafsil",
    description="Faol provider profilini qaytaradi (nofaol yoki topilmasa `404`).",
    responses={
        404: {"description": "Provider topilmadi."},
    },
)
def get_provider_detail(
    provider_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> ServiceProvider:
    """Faol provider tafsilotlarini qaytaradi."""
    provider = provider_service.get_public_provider(db, provider_id)
    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider topilmadi.",
        )
    return provider


@router.get(
    "/{provider_id}/services",
    response_model=list[ServiceRead],
    summary="Provider’ning faol xizmatlari",
    description="Faol provider’ning faqat `is_active=True` bo‘lgan xizmatlarini qaytaradi.",
    responses={
        404: {"description": "Provider topilmadi."},
    },
)
def list_provider_public_services(
    provider_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> list[Service]:
    """Provider’ning faqat faol xizmatlarini qaytaradi."""
    provider = provider_service.get_public_provider(db, provider_id)
    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider topilmadi.",
        )
    return provider_service.list_public_services(db, provider)


@router.get(
    "/{provider_id}/slots",
    response_model=list[PublicTimeSlotRead],
    summary="Bo‘sh va kelajakdagi slotlar",
    description=(
        "Faqat `status=available` va kelajakdagi slotlarni qaytaradi (BR-4). "
        "`service_id` berilsa, faqat shu xizmat davomiyligi sig‘adigan slotlar qoladi (BR-8)."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Xizmat nofaol (`service_inactive`) yoki boshqa ustaga tegishli (`slot_service_mismatch`).",
        },
        404: {"description": "Provider yoki xizmat topilmadi."},
    },
)
def list_provider_public_slots(
    provider_id: int,
    db: Annotated[Session, Depends(get_db)],
    target_date: Annotated[
        date | None,
        Query(alias="date", description="Sana bo‘yicha filtr (`YYYY-MM-DD`, Toshkent vaqti bo‘yicha)."),
    ] = None,
    service_id: Annotated[
        int | None,
        Query(ge=1, description="Xizmat ID’si (shu xizmat davomiyligi sig‘adigan slotlarni filtrlaydi, BR-8)."),
    ] = None,
) -> list[TimeSlot]:
    """Mijozlar uchun bo‘sh va kelajakdagi slotlarni filtrlab qaytaradi."""
    provider = provider_service.get_public_provider(db, provider_id)
    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider topilmadi.",
        )

    slots = slot_service.list_public_slots(
        db,
        provider,
        target_date=target_date,
        service_id=service_id,
    )
    if slots is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Xizmat topilmadi.",
        )
    return slots
