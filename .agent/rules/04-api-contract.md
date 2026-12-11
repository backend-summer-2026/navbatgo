---
trigger: glob
globs: **/app/api/**, **/app/schemas/**, **/app/main.py
---

# API shartnomasi, xato kodlari va validatsiya

Bu qoida `README.md` §11, §12 va §13 ga asoslanadi. Barcha endpointlar `/api/v1` prefiksi bilan boshlanadi (xizmat endpointlari bundan mustasno).

## Endpointlar jadvali

### Auth (`tags=["Auth"]`)
| Method | Endpoint | Kim uchun | Status |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Hamma | `201` |
| `POST` | `/api/v1/auth/login` | Hamma (`OAuth2PasswordRequestForm`, `username` = email) | `200` |
| `POST` | `/api/v1/auth/refresh` | Hamma | `200` |
| `GET` | `/api/v1/auth/me` | Login qilgan | `200` |
| `PATCH` | `/api/v1/auth/me` | Login qilgan (faqat `full_name`, `phone_number`; `role`/`email` yo‘q) | `200` |

### Provider kabineti (`tags=["Provider"]`, faqat `provider`)
| Method | Endpoint | Tavsif | Status |
| --- | --- | --- | --- |
| `POST` | `/api/v1/provider/profile` | Profil yaratish (ikkinchisi → `409 profile_exists`) | `201` |
| `GET` | `/api/v1/provider/profile` | O‘z profili | `200` |
| `PATCH` | `/api/v1/provider/profile` | Profilni tahrirlash | `200` |
| `GET` | `/api/v1/provider/services` | O‘z xizmatlari (faol va nofaol) | `200` |
| `POST` | `/api/v1/provider/services` | Xizmat qo‘shish | `201` |
| `PATCH` | `/api/v1/provider/services/{service_id}` | Xizmatni tahrirlash | `200` |
| `DELETE` | `/api/v1/provider/services/{service_id}` | O‘chirish (navbati bo‘lsa → `409 service_has_appointments`) | `204` |
| `GET` | `/api/v1/provider/working-hours` | Haftalik ish vaqti | `200` |
| `PUT` | `/api/v1/provider/working-hours` | Butun haftani bir so‘rovda saqlash | `200` |
| `GET` | `/api/v1/provider/slots` | O‘z slotlari (`?date_from=&date_to=&status=`) | `200` |
| `POST` | `/api/v1/provider/slots` | Bitta slotni qo‘lda yaratish | `201` |
| `POST` | `/api/v1/provider/slots/generate` | Ish vaqti asosida slotlar generatsiyasi (`{created, skipped}`) | `201` |
| `PATCH` | `/api/v1/provider/slots/{slot_id}` | Bloklash / blokdan chiqarish | `200` |
| `DELETE` | `/api/v1/provider/slots/{slot_id}` | Slotni o‘chirish (`booked` bo‘lsa → `409 slot_booked`) | `204` |
| `GET` | `/api/v1/provider/appointments` | O‘z navbatlari (`?status=&date=&page=&size=`) | `200` |
| `POST` | `/api/v1/provider/appointments/{id}/confirm` | Navbatni tasdiqlash | `200` |
| `POST` | `/api/v1/provider/appointments/{id}/cancel` | Bekor qilish (`reason` majburiy, 3–500 belgi) | `200` |

### Katalog (`tags=["Catalog"]`, ochiq)
| Method | Endpoint | Tavsif | Status |
| --- | --- | --- | --- |
| `GET` | `/api/v1/providers` | Faol provider’lar (`?category=&search=&page=&size=`) | `200` |
| `GET` | `/api/v1/providers/{provider_id}` | Provider haqida batafsil | `200` |
| `GET` | `/api/v1/providers/{provider_id}/services` | Faqat faol xizmatlar | `200` |
| `GET` | `/api/v1/providers/{provider_id}/slots` | Faqat `available` va kelajakdagi slotlar (`?date=&service_id=`) | `200` |

### Navbatlar (`tags=["Appointments"]`, faqat `client`)
| Method | Endpoint | Tavsif | Status |
| --- | --- | --- | --- |
| `POST` | `/api/v1/appointments` | Navbat band qilish | `201` |
| `GET` | `/api/v1/appointments/my` | O‘z navbatlari tarixi (`?status=&page=&size=`) | `200` |
| `GET` | `/api/v1/appointments/{id}` | Bitta navbat (faqat o‘ziniki, aks holda `404`) | `200` |
| `POST` | `/api/v1/appointments/{id}/cancel` | Bekor qilish (`reason` ixtiyoriy) | `200` |

### Telegram (`tags=["Telegram"]`) va xizmat endpointlari
- `POST /api/v1/telegram/link` — login qilgan foydalanuvchi (`{"link": "..."}`).
- `POST /api/v1/telegram/confirm` — faqat bot (`X-Bot-Secret` header).
- `GET /health` → `{"status": "ok"}`; `/docs`, `/redoc`, `/openapi.json`.

## HTTP status kodlari

- `200 OK` — o‘qish, yangilash, amal (`confirm`/`cancel`).
- `201 Created` — yangi obyekt yaratildi.
- `204 No Content` — muvaffaqiyatli o‘chirildi.
- `400 Bad Request` — **biznes qoida** buzildi (Pydantic validatsiya emas).
- `401 Unauthorized` — token yo‘q, yaroqsiz yoki muddati o‘tgan.
- `403 Forbidden` — rol mos emas (`client` provider endpointini chaqirdi va h.k.).
- `404 Not Found` — obyekt topilmadi **yoki foydalanuvchiga tegishli emas** (begona resursga `403` emas `404`).
- `409 Conflict` — holat bilan to‘qnashuv (slot band, noto‘g‘ri status o‘tishi, kesishish, profil mavjud).
- `422 Unprocessable Entity` — Pydantic kirish validatsiyasi xatosi (FastAPI standarti).

## Biznes xato formati va ruxsat etilgan `code` ro‘yxati

Barcha `BusinessError` javoblari yagona formatda qaytadi: `{"detail": "...", "code": "..."}`.

| `code` | Status | `detail` namunasi |
| --- | --- | --- |
| `slot_not_found` | `404` | Vaqt topilmadi. |
| `slot_not_available` | `409` | Bu vaqt allaqachon band qilingan. |
| `slot_in_past` | `400` | O‘tgan vaqtni band qilib bo‘lmaydi. |
| `slot_service_mismatch` | `400` | Xizmat va vaqt bitta ustaga tegishli emas. |
| `service_too_long` | `400` | Xizmat davomiyligi tanlangan vaqtga sig‘maydi. |
| `service_inactive` | `400` | Bu xizmat hozir mavjud emas. |
| `invalid_status_transition` | `409` | Navbatni bu holatga o‘tkazib bo‘lmaydi. |
| `appointment_started` | `400` | Boshlangan uchrashuvni bekor qilib bo‘lmaydi. |
| `slot_overlap` | `409` | Bu vaqt mavjud slot bilan kesishadi. |
| `slot_booked` | `409` | Band qilingan slotni o‘zgartirib bo‘lmaydi. |
| `service_has_appointments` | `409` | Navbati bor xizmatni o‘chirib bo‘lmaydi. Uni nofaol qiling. |
| `profile_required` | `400` | Avval provider profilini yarating. |
| `profile_exists` | `409` | Profil allaqachon mavjud. |

Yangi `code` o‘zicha o‘ylab topilmaydi — kerak bo‘lsa `000-approval-gates.md` B-bo‘limi bo‘yicha ruxsat olinadi.

## Pagination (`Page[T]`)

Barcha sahifalanadigan ro‘yxatlar `app/schemas/common.py` dagi umumiy `Page[T]` sxemasida qaytadi:
`{"items": [...], "total": 42, "page": 1, "size": 20, "pages": 3}`.
Standart parametrlar: `page >= 1` (default `1`), `1 <= size <= 100` (default `20`).

## Validation qoidalari (`README.md` §13.3)

- **User:** `email` (`EmailStr`, unikal); `password` (kamida 8 belgi, kamida 1 harf va 1 raqam); `phone_number` (`^\+998\d{9}$`); `role` (faqat `client` | `provider`, boshqasi `422`).
- **ServiceProvider:** `business_name` (2–150 belgi); `category` (`barbershop` | `repair` | `tutor` | `other`).
- **Service:** `name` (2–150 belgi); `price >= 0`; `duration_minutes` (5–480).
- **WorkingHours:** 7 ta kun, har `weekday` (0–6) faqat 1 marta; `is_day_off = false` bo‘lsa `start_time` va `end_time` majburiy hamda `end_time > start_time`.
- **TimeSlot / generatsiya:** `end_at > start_at`, `start_at` kelajakda; `date_to >= date_from`, oraliq ≤ 30 kun; `slot_minutes` 15–240.
- **Appointment:** `note` ≤ 500 belgi; provider bekor qilganda `reason` majburiy (3–500 belgi), mijozda ixtiyoriy (≤ 500 belgi).

## Swagger, Auth va CORS

- Har bir endpointda `summary`, `description`, `response_model` va xato holatlari uchun `responses={...}` (`ErrorResponse` bilan) ko‘rsatiladi.
- Sxemalarda `model_config = ConfigDict(json_schema_extra={"examples": [...]})` orqali `README.md` §12 namunalari beriladi.
- Swagger “Authorize” ishlashi uchun `OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")` ishlatiladi.
- CORS `CORSMiddleware` orqali `.env` dagi `CORS_ORIGINS` ro‘yxatidan sozlanadi.
