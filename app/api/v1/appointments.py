"""Mijoz navbatlari (`/api/v1/appointments`) endpointlari."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.database import get_db
from app.models.appointment import Appointment, AppointmentStatus, CancelledBy
from app.models.user import User, UserRole
from app.notifications.telegram import (
    notify_appointment_cancelled,
    notify_new_appointment,
)
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentRead,
    ClientCancelRequest,
)
from app.schemas.common import ErrorResponse, Page
from app.services import booking_service

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=AppointmentRead,
    summary="Navbat band qilish",
    description=(
        "Faqat `client` rolidagi foydalanuvchi bo‘sh va kelajakdagi slotga faol xizmatni band qiladi. "
        "Race condition’ga qarshi `SELECT ... FOR UPDATE` va partial unique index ishlaydi (BR-1)."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": (
                "Biznes qoida buzildi (`service_inactive`, `slot_service_mismatch`, "
                "`slot_in_past`, `service_too_long`)."
            ),
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat mijoz (`client`) navbat band qila oladi."},
        404: {
            "model": ErrorResponse,
            "description": "Xizmat yoki vaqt sloti topilmadi (`slot_not_found`).",
        },
        409: {
            "model": ErrorResponse,
            "description": "Bu vaqt allaqachon band qilingan (`slot_not_available`).",
        },
    },
)
def create_appointment(
    data: AppointmentCreate,
    background_tasks: BackgroundTasks,
    client: Annotated[User, Depends(require_role(UserRole.CLIENT))],
    db: Annotated[Session, Depends(get_db)],
) -> Appointment:
    """Mijoz uchun yangi navbat band qiladi."""
    appointment = booking_service.book(db, client, data)
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Xizmat topilmadi.",
        )
    background_tasks.add_task(notify_new_appointment, appointment.id)
    return appointment


@router.get(
    "/my",
    response_model=Page[AppointmentRead],
    summary="O‘z navbatlari tarixi",
    description="Mijozning barcha navbatlarini (bekor qilinganlar ham) status va sahifalash bilan qaytaradi (BR-3, BR-5).",
    responses={
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat mijoz (`client`) roli uchun ruxsat etiladi."},
    },
)
def list_my_appointments(
    client: Annotated[User, Depends(require_role(UserRole.CLIENT))],
    db: Annotated[Session, Depends(get_db)],
    appt_status: Annotated[
        AppointmentStatus | None,
        Query(alias="status", description="Navbat holati bo‘yicha filtr (`pending`, `confirmed`, `cancelled`, `completed`)."),
    ] = None,
    page: Annotated[int, Query(ge=1, description="Sahifa raqami (1 dan boshlanadi).")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Bitta sahifadagi yozuvlar soni (1–100).")] = 20,
) -> Page[AppointmentRead]:
    """Mijozning o‘z navbatlari tarixini sahifalab qaytaradi."""
    items, total = booking_service.list_client_appointments(
        db,
        client,
        appt_status=appt_status,
        page=page,
        size=size,
    )
    return Page.create(
        items=[AppointmentRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{appointment_id}",
    response_model=AppointmentRead,
    summary="Bitta navbat tafsiloti",
    description="Faqat mijozning o‘z navbatini qaytaradi; begona yoki mavjud bo‘lmasa `404` (BR-3).",
    responses={
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat mijoz (`client`) roli uchun ruxsat etiladi."},
        404: {"description": "Navbat topilmadi."},
    },
)
def get_my_appointment(
    appointment_id: int,
    client: Annotated[User, Depends(require_role(UserRole.CLIENT))],
    db: Annotated[Session, Depends(get_db)],
) -> Appointment:
    """Mijozning bitta navbatini qaytaradi."""
    appointment = booking_service.get_client_appointment(db, client, appointment_id)
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Navbat topilmadi.",
        )
    return appointment


@router.post(
    "/{appointment_id}/cancel",
    response_model=AppointmentRead,
    summary="Navbatni bekor qilish (mijoz)",
    description=(
        "Mijoz faqat o‘z navbatini bekor qiladi (`reason` ixtiyoriy). "
        "Navbat tarixda saqlanadi (BR-5), kelajak slot esa yana `available` bo‘ladi (BR-10)."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Uchrashuv allaqachon boshlangan (`appointment_started`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat mijoz (`client`) roli uchun ruxsat etiladi."},
        404: {"description": "Navbat topilmadi."},
        409: {
            "model": ErrorResponse,
            "description": "Noto‘g‘ri status o‘tishi (`invalid_status_transition`).",
        },
    },
)
def cancel_client_appointment(
    appointment_id: int,
    background_tasks: BackgroundTasks,
    client: Annotated[User, Depends(require_role(UserRole.CLIENT))],
    db: Annotated[Session, Depends(get_db)],
    data: ClientCancelRequest | None = None,
) -> Appointment:
    """Mijoz o‘z navbatini bekor qiladi."""
    reason = data.reason if data is not None else None
    appointment = booking_service.cancel_by_client(db, client, appointment_id, reason=reason)
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Navbat topilmadi.",
        )
    background_tasks.add_task(
        notify_appointment_cancelled,
        appointment.id,
        CancelledBy.CLIENT.value,
    )
    return appointment
