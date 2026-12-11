# NavbatGo — API endpointlar va JSON namunalari (`README.md` §11–§12)

Barcha biznes endpointlari `/api/v1` prefiksi bilan boshlanadi.

## 1. Auth (`tags=["Auth"]`)

- `POST /api/v1/auth/register` (`201`) — Hamma
  - Request:
    ```json
    {
      "email": "aziz@example.com",
      "password": "StrongPass123!",
      "full_name": "Aziz Karimov",
      "phone_number": "+998901234567",
      "role": "client"
    }
    ```
  - Response (`UserRead`, parolsiz):
    ```json
    {
      "id": 7,
      "email": "aziz@example.com",
      "full_name": "Aziz Karimov",
      "phone_number": "+998901234567",
      "role": "client",
      "telegram_linked": false,
      "created_at": "2026-12-01T10:15:00+05:00"
    }
    ```
- `POST /api/v1/auth/login` (`200`) — Hamma, `application/x-www-form-urlencoded` (`OAuth2PasswordRequestForm`: `username=<email>&password=...`)
  - Response:
    ```json
    {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
      "token_type": "bearer"
    }
    ```
- `POST /api/v1/auth/refresh` (`200`) — Hamma (`{"refresh_token": "..."}` → yangi `access_token`)
- `GET /api/v1/auth/me` (`200`) — Login qilgan (`UserRead`)
- `PATCH /api/v1/auth/me` (`200`) — Login qilgan (faqat `full_name`, `phone_number`; `role` va `email` o‘zgartirilmaydi)

## 2. Provider kabineti (`tags=["Provider"]`, faqat `provider`)

- `POST /api/v1/provider/profile` (`201`, faqat `require_role(PROVIDER)`) — ikkinchi urinish `409 profile_exists`
  ```json
  {
    "business_name": "Barber Aziz",
    "category": "barbershop",
    "description": "Erkaklar sartaroshxonasi. 10 yillik tajriba.",
    "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
    "phone_number": "+998901112233"
  }
  ```
- `GET /api/v1/provider/profile` (`200`, `get_current_provider`)
- `PATCH /api/v1/provider/profile` (`200`, `get_current_provider`)
- `GET /api/v1/provider/services` (`200`) — o‘z xizmatlari (faol va nofaol)
- `POST /api/v1/provider/services` (`201`)
  ```json
  {
    "name": "Soch olish",
    "description": "Klassik yoki zamonaviy soch turmagi",
    "price": 80000,
    "duration_minutes": 30
  }
  ```
- `PATCH /api/v1/provider/services/{service_id}` (`200`) — narx, davomiylik, `is_active`, nom, tavsif
- `DELETE /api/v1/provider/services/{service_id}` (`204`) — navbati bo‘lsa `409 service_has_appointments` (BR-15)
- `GET /api/v1/provider/working-hours` (`200`) — haftalik ish vaqti (0..6)
- `PUT /api/v1/provider/working-hours` (`200`) — 7 kunni bir so‘rovda saqlash:
  ```json
  {
    "days": [
      { "weekday": 0, "start_time": "09:00", "end_time": "18:00", "is_day_off": false },
      { "weekday": 6, "start_time": null, "end_time": null, "is_day_off": true }
    ]
  }
  ```
- `GET /api/v1/provider/slots` (`200`) — `?date_from=&date_to=&status=`
- `POST /api/v1/provider/slots` (`201`) — bitta slotni qo‘lda yaratish (kesishsa `409 slot_overlap`)
- `POST /api/v1/provider/slots/generate` (`201`)
  - Request: `{"date_from": "2026-12-07", "date_to": "2026-12-13", "slot_minutes": 30}`
  - Response: `{"created": 100, "skipped": 0}`
- `PATCH /api/v1/provider/slots/{slot_id}` (`200`) — bloklash (`blocked`) / blokdan chiqarish (`available`); `booked` bo‘lsa `409 slot_booked`
- `DELETE /api/v1/provider/slots/{slot_id}` (`204`) — `booked` bo‘lsa `409 slot_booked`
- `GET /api/v1/provider/appointments` (`200`) — `?status=&date=&page=&size=` (`Page[...]`)
- `POST /api/v1/provider/appointments/{id}/confirm` (`200`) — `pending` → `confirmed` + T2
- `POST /api/v1/provider/appointments/{id}/cancel` (`200`) — `reason` majburiy (3–500 belgi) + T3
  - Request: `{"reason": "Kasal bo‘lib qoldim, boshqa kunga yoziling."}`
  - Response:
    ```json
    {
      "id": 58,
      "status": "cancelled",
      "cancelled_by": "provider",
      "cancel_reason": "Kasal bo‘lib qoldim, boshqa kunga yoziling.",
      "cancelled_at": "2026-12-06T18:05:00+05:00"
    }
    ```

## 3. Katalog (`tags=["Catalog"]`, ochiq)

- `GET /api/v1/providers` (`200`) — faqat `is_active=true`; `?category=&search=&page=&size=` (`Page[...]`)
- `GET /api/v1/providers/{provider_id}` (`200`) — provider tafsiloti (nofaol/yo‘q → `404`)
- `GET /api/v1/providers/{provider_id}/services` (`200`) — faqat `is_active=true` xizmatlar
- `GET /api/v1/providers/{provider_id}/slots` (`200`) — faqat `status=available` va kelajakdagi slotlar; `?date=2026-12-07&service_id=5` (`service_id` berilsa BR-8 bo‘yicha filtrlanadi)
  ```json
  [
    { "id": 101, "start_at": "2026-12-07T09:00:00+05:00", "end_at": "2026-12-07T09:30:00+05:00" }
  ]
  ```

## 4. Navbatlar (`tags=["Appointments"]`, faqat `client`)

- `POST /api/v1/appointments` (`201`) + T1
  - Request: `{"service_id": 5, "time_slot_id": 104, "note": "Soqolni ham to‘g‘rilab bersangiz"}`
  - Response:
    ```json
    {
      "id": 58,
      "status": "pending",
      "service_name": "Soch olish",
      "price": 80000,
      "note": "Soqolni ham to‘g‘rilab bersangiz",
      "start_at": "2026-12-07T10:30:00+05:00",
      "end_at": "2026-12-07T11:00:00+05:00",
      "provider": {
        "id": 3,
        "business_name": "Barber Aziz",
        "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
        "phone_number": "+998901112233"
      },
      "created_at": "2026-12-01T12:40:00+05:00"
    }
    ```
- `GET /api/v1/appointments/my` (`200`) — `?status=&page=&size=` (`Page[...]`), barcha statuslar (bekor qilinganlar ham)
- `GET /api/v1/appointments/{id}` (`200`) — faqat o‘ziniki, aks holda `404`
- `POST /api/v1/appointments/{id}/cancel` (`200`) — `reason` ixtiyoriy (`{"reason": "..."}` yoki bo‘sh) + T3

## 5. Telegram (`tags=["Telegram"]`) va xizmat

- `POST /api/v1/telegram/link` (`200`) — login qilgan → `{"link": "https://t.me/NavbatGoBot?start=..."}`
- `POST /api/v1/telegram/confirm` (`200`) — faqat bot (`X-Bot-Secret`), `{"token": "...", "chat_id": 123456789}`
- `GET /health` (`200`) → `{"status": "ok"}`
- `GET /docs`, `GET /redoc`, `GET /openapi.json`

## 6. Pagination (`Page[T]`) va xato (`ErrorResponse`)

```json
{ "items": [], "total": 42, "page": 1, "size": 20, "pages": 3 }
```
```json
{ "detail": "Bu vaqt allaqachon band qilingan.", "code": "slot_not_available" }
```
