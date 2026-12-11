"""Provider kabineti (`/api/v1/provider`) endpointlari."""

from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_provider, require_role
from app.core.database import get_db
from app.models.appointment import Appointment, AppointmentStatus, CancelledBy
from app.models.provider import ServiceProvider
from app.models.service import Service
from app.models.time_slot import SlotStatus, TimeSlot
from app.models.user import User, UserRole
from app.models.working_hours import WorkingHours
from app.notifications.telegram import (
    notify_appointment_cancelled,
    notify_appointment_confirmed,
)
from app.schemas.appointment import ProviderAppointmentRead, ProviderCancelRequest
from app.schemas.common import ErrorResponse, Page
from app.schemas.provider import ProviderCreate, ProviderRead, ProviderUpdate
from app.schemas.service import ServiceCreate, ServiceRead, ServiceUpdate
from app.schemas.time_slot import (
    SlotGenerateRequest,
    SlotGenerateResponse,
    TimeSlotCreate,
    TimeSlotRead,
    TimeSlotUpdate,
)
from app.schemas.working_hours import WorkingHoursRead, WorkingHoursUpdate
from app.services import booking_service, provider_service, slot_service

router = APIRouter(prefix="/provider", tags=["Provider"])


@router.post(
    "/profile",
    status_code=status.HTTP_201_CREATED,
    response_model=ProviderRead,
    summary="Provider profilini yaratish",
    description="Provider rolidagi foydalanuvchi uchun yagona biznes profilini yaratadi.",
    responses={
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        409: {
            "model": ErrorResponse,
            "description": "Profil allaqachon mavjud (`profile_exists`).",
        },
    },
)
def create_provider_profile(
    data: ProviderCreate,
    user: Annotated[User, Depends(require_role(UserRole.PROVIDER))],
    db: Annotated[Session, Depends(get_db)],
) -> ServiceProvider:
    """Yangi provider profilini yaratadi."""
    return provider_service.create_profile(db, user, data)


@router.get(
    "/profile",
    response_model=ProviderRead,
    summary="O‘z provider profilini ko‘rish",
    description="Joriy provider’ning biznes profilini qaytaradi (profil yo‘q bo‘lsa `400 profile_required`).",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def get_provider_profile(
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
) -> ServiceProvider:
    """Joriy provider profilini qaytaradi."""
    return provider


@router.patch(
    "/profile",
    response_model=ProviderRead,
    summary="Provider profilini tahrirlash",
    description="Joriy provider’ning biznes profili maydonlarini qisman yangilaydi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def update_provider_profile(
    data: ProviderUpdate,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> ServiceProvider:
    """Joriy provider profilini yangilaydi."""
    return provider_service.update_profile(db, provider, data)


@router.get(
    "/services",
    response_model=list[ServiceRead],
    summary="O‘z xizmatlari ro‘yxati",
    description="Joriy provider’ning barcha (faol va nofaol) xizmatlarini qaytaradi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def list_provider_services(
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> list[Service]:
    """Provider’ning barcha xizmatlarini qaytaradi."""
    return provider_service.list_services(db, provider)


@router.post(
    "/services",
    status_code=status.HTTP_201_CREATED,
    response_model=ServiceRead,
    summary="Yangi xizmat qo‘shish",
    description="Joriy provider uchun yangi xizmat turini yaratadi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def create_provider_service(
    data: ServiceCreate,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> Service:
    """Provider uchun yangi xizmat yaratadi."""
    return provider_service.create_service(db, provider, data)


@router.patch(
    "/services/{service_id}",
    response_model=ServiceRead,
    summary="Xizmatni tahrirlash",
    description="Faqat o‘z xizmatini tahrirlaydi; begona yoki topilmagan xizmat uchun `404` qaytaradi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        404: {"description": "Xizmat topilmadi."},
    },
)
def update_provider_service(
    service_id: int,
    data: ServiceUpdate,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> Service:
    """Provider’ning o‘z xizmatini yangilaydi."""
    service = provider_service.update_service(db, provider, service_id, data)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Xizmat topilmadi.",
        )
    return service


@router.delete(
    "/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Xizmatni o‘chirish",
    description="O‘z xizmatini o‘chiradi. Navbati bor xizmat o‘chirilmaydi (`409 service_has_appointments`).",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        404: {"description": "Xizmat topilmadi."},
        409: {
            "model": ErrorResponse,
            "description": "Navbati bor xizmatni o‘chirib bo‘lmaydi (`service_has_appointments`).",
        },
    },
)
def delete_provider_service(
    service_id: int,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Provider’ning o‘z xizmatini o‘chiradi."""
    deleted = provider_service.delete_service(db, provider, service_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Xizmat topilmadi.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/working-hours",
    response_model=list[WorkingHoursRead],
    summary="Haftalik ish vaqtini ko‘rish",
    description="Joriy provider’ning haftalik (0=Dushanba … 6=Yakshanba) ish vaqtini qaytaradi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def get_provider_working_hours(
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WorkingHours]:
    """Provider’ning haftalik ish vaqtini qaytaradi."""
    return provider_service.get_working_hours(db, provider)


@router.put(
    "/working-hours",
    response_model=list[WorkingHoursRead],
    summary="Haftalik ish vaqtini saqlash",
    description="Butun haftaning 7 kuni (0..6) uchun ish vaqtini bir so‘rovda yaratadi yoki yangilaydi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        422: {"description": "7 kunlik ish vaqti validatsiyasidan o‘tmadi (BR-16)."},
    },
)
def put_provider_working_hours(
    data: WorkingHoursUpdate,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WorkingHours]:
    """Provider’ning 7 kunlik ish vaqtini saqlaydi."""
    return provider_service.upsert_working_hours(db, provider, data)


@router.get(
    "/slots",
    response_model=list[TimeSlotRead],
    summary="O‘z slotlari ro‘yxati",
    description="Provider’ning o‘z vaqt slotlarini sana oralig‘i va status bo‘yicha qaytaradi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def list_provider_slots(
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[
        date | None,
        Query(description="Boshlanish sanasi (`YYYY-MM-DD`, shu kun ham kiradi)."),
    ] = None,
    date_to: Annotated[
        date | None,
        Query(description="Tugash sanasi (`YYYY-MM-DD`, shu kun ham kiradi)."),
    ] = None,
    slot_status: Annotated[
        SlotStatus | None,
        Query(alias="status", description="Slot holati bo‘yicha filtr (`available`, `booked`, `blocked`)."),
    ] = None,
) -> list[TimeSlot]:
    """Provider’ning o‘z slotlarini filtrlab qaytaradi."""
    return slot_service.list_provider_slots(
        db,
        provider,
        date_from=date_from,
        date_to=date_to,
        slot_status=slot_status,
    )


@router.post(
    "/slots",
    status_code=status.HTTP_201_CREATED,
    response_model=TimeSlotRead,
    summary="Bitta slotni qo‘lda yaratish",
    description="Kelajakdagi bitta slotni kesishish tekshiruvi (BR-13) bilan yaratadi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Profil yo‘q (`profile_required`) yoki o‘tgan vaqt (`slot_in_past`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        409: {
            "model": ErrorResponse,
            "description": "Mavjud slot bilan kesishadi (`slot_overlap`).",
        },
        422: {"description": "Timezone’siz yoki noto‘g‘ri vaqt oralig‘i."},
    },
)
def create_provider_slot(
    data: TimeSlotCreate,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> TimeSlot:
    """Provider uchun bitta slot yaratadi."""
    return slot_service.create_slot(db, provider, data)


@router.post(
    "/slots/generate",
    status_code=status.HTTP_201_CREATED,
    response_model=SlotGenerateResponse,
    summary="Ish vaqti asosida slotlar generatsiyasi",
    description="Haftalik ish vaqtiga qarab tanlangan sana oralig‘ida (≤ 30 kun) bo‘sh slotlarni idempotent yaratadi.",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        422: {"description": "Sana oralig‘i yoki `slot_minutes` noto‘g‘ri."},
    },
)
def generate_provider_slots(
    data: SlotGenerateRequest,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> SlotGenerateResponse:
    """Provider’ning haftalik ish vaqti bo‘yicha slotlarni avtomatik yaratadi."""
    return slot_service.generate_slots(db, provider, data)


@router.patch(
    "/slots/{slot_id}",
    response_model=TimeSlotRead,
    summary="Slotni bloklash yoki blokdan chiqarish",
    description="Bo‘sh slotni `blocked`, bloklangan slotni `available` holatiga o‘tkazadi (`booked` → `409 slot_booked`).",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        404: {"description": "Slot topilmadi."},
        409: {
            "model": ErrorResponse,
            "description": "Band qilingan slotni o‘zgartirib bo‘lmaydi (`slot_booked`).",
        },
    },
)
def update_provider_slot(
    slot_id: int,
    data: TimeSlotUpdate,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> TimeSlot:
    """Provider’ning o‘z slotini bloklaydi yoki ochadi."""
    slot = slot_service.update_slot_status(db, provider, slot_id, data)
    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Slot topilmadi.",
        )
    return slot


@router.delete(
    "/slots/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Slotni o‘chirish",
    description="O‘z slotini o‘chiradi (`booked` bo‘lsa `409 slot_booked`, BR-14).",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        404: {"description": "Slot topilmadi."},
        409: {
            "model": ErrorResponse,
            "description": "Band qilingan slotni o‘chirib bo‘lmaydi (`slot_booked`).",
        },
    },
)
def delete_provider_slot(
    slot_id: int,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Provider’ning o‘z slotini o‘chiradi."""
    deleted = slot_service.delete_slot(db, provider, slot_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Slot topilmadi.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/appointments",
    response_model=Page[ProviderAppointmentRead],
    summary="Provider navbatlari ro‘yxati",
    description="Provider’ning o‘z navbatlarini status, sana va sahifalash bilan qaytaradi (BR-2).",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Avval provider profilini yarating (`profile_required`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
    },
)
def list_provider_appointments(
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
    appt_status: Annotated[
        AppointmentStatus | None,
        Query(alias="status", description="Navbat holati bo‘yicha filtr (`pending`, `confirmed`, `cancelled`, `completed`)."),
    ] = None,
    target_date: Annotated[
        date | None,
        Query(alias="date", description="Uchrashuv sanasi (`YYYY-MM-DD`, Toshkent vaqti bo‘yicha)."),
    ] = None,
    page: Annotated[int, Query(ge=1, description="Sahifa raqami (1 dan boshlanadi).")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Bitta sahifadagi yozuvlar soni (1–100).")] = 20,
) -> Page[ProviderAppointmentRead]:
    """Provider’ning o‘z navbatlari ro‘yxatini sahifalab qaytaradi."""
    items, total = booking_service.list_provider_appointments(
        db,
        provider,
        appt_status=appt_status,
        target_date=target_date,
        page=page,
        size=size,
    )
    return Page.create(
        items=[ProviderAppointmentRead.model_validate(item) for item in items],
        total=total,
        page=page,
        size=size,
    )


@router.post(
    "/appointments/{appointment_id}/confirm",
    response_model=ProviderAppointmentRead,
    summary="Navbatni tasdiqlash",
    description="Provider o‘ziga tegishli `pending` navbatni `confirmed` holatiga o‘tkazadi (BR-2, BR-11).",
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Profil yo‘q (`profile_required`) yoki uchrashuv boshlangan (`appointment_started`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        404: {"description": "Navbat topilmadi."},
        409: {
            "model": ErrorResponse,
            "description": "Noto‘g‘ri status o‘tishi (`invalid_status_transition`).",
        },
    },
)
def confirm_provider_appointment(
    appointment_id: int,
    background_tasks: BackgroundTasks,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> Appointment:
    """Provider o‘z navbatini tasdiqlaydi."""
    appointment = booking_service.confirm(db, provider, appointment_id)
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Navbat topilmadi.",
        )
    background_tasks.add_task(notify_appointment_confirmed, appointment.id)
    return appointment


@router.post(
    "/appointments/{appointment_id}/cancel",
    response_model=ProviderAppointmentRead,
    summary="Navbatni bekor qilish (provider)",
    description=(
        "Provider o‘z navbatini majburiy sabab (`reason`, 3–500 belgi) bilan bekor qiladi. "
        "Navbat tarixda saqlanadi (BR-5), kelajak slot esa yana `available` bo‘ladi (BR-10)."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Profil yo‘q (`profile_required`) yoki uchrashuv boshlangan (`appointment_started`).",
        },
        401: {"description": "Avtorizatsiya talab qilinadi."},
        403: {"description": "Faqat provider roli uchun ruxsat etiladi."},
        404: {"description": "Navbat topilmadi."},
        409: {
            "model": ErrorResponse,
            "description": "Noto‘g‘ri status o‘tishi (`invalid_status_transition`).",
        },
        422: {"description": "Bekor qilish sababi kiritilmagan yoki 3 belgidan qisqa."},
    },
)
def cancel_provider_appointment(
    appointment_id: int,
    data: ProviderCancelRequest,
    background_tasks: BackgroundTasks,
    provider: Annotated[ServiceProvider, Depends(get_current_provider)],
    db: Annotated[Session, Depends(get_db)],
) -> Appointment:
    """Provider o‘z navbatini sabab bilan bekor qiladi."""
    appointment = booking_service.cancel_by_provider(db, provider, appointment_id, reason=data.reason)
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Navbat topilmadi.",
        )
    background_tasks.add_task(
        notify_appointment_cancelled,
        appointment.id,
        CancelledBy.PROVIDER.value,
    )
    return appointment
