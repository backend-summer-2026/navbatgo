---
name: add-endpoint
description: >-
  NavbatGo’da har qanday REST API endpointini qo‘shish yoki o‘zgartirishda
  (Auth, Provider, Catalog, Appointments, Telegram) ishlatiladi:
  sxema → servis → router → test → Swagger tartibini ta’minlaydi.
  (keywords: add endpoint, create route, api v1, fastapi router)
---

# Yangi REST endpoint qo‘shish tartibi

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol. **Tasdiqsiz keyingi qadamga o‘tma.**

## Qadamlar

1. **Spetsifikatsiyani tekshirish:**
   - [endpoints.md](./references/endpoints.md) dan shu endpointning method, path, status kodi, request/response formati va xato kodlarini top.
   - Agar endpoint `README.md` spetsifikatsiyasida **yo‘q** bo‘lsa, to‘xta va `000-approval-gates.md` B-bo‘limi bo‘yicha ruxsat so‘ra.

2. **Pydantic v2 sxemalar (`app/schemas/`):**
   - Kirish (`XCreate` / `XUpdate`) va chiqish (`XRead`) uchun **alohida** sxemalar yoz.
   - `model_config = ConfigDict(from_attributes=True)` ishlat; `json_schema_extra={"examples": [...]}` bilan Swagger namunasini qo‘sh.
   - `04-api-contract.md` dagi validatsiya qoidalarini (`Field(...)`, `@field_validator`, `@model_validator`) kirit.
   - Ro‘yxat endpointi bo‘lsa `Page[T]` (`app/schemas/common.py`) dan foydalan.

3. **Biznes logika (`app/services/`):**
   - Barcha biznes qoidalar va DB so‘rovlarini servis funksiyasiga yoz (router ichida emas).
   - Egasi bo‘yicha filtrni SQL `WHERE` ichida bajar (BR-2/3), begona resursga `404` qaytar (`BusinessError` yoki topilmaganlik).
   - Servisda `HTTPException` ishlatma — faqat `BusinessError(code, message, status_code)`.
   - Ro‘yxat/bog‘langan obyektlarda `selectinload()` / `joinedload()` bilan N+1 oldini ol.

4. **Router (`app/api/v1/`):**
   - To‘g‘ri dependency zanjirini ula (`get_current_user`, `require_role(...)`, `get_current_provider`).
   - `status_code`, `response_model`, `summary`, `description` (o‘zbekcha) va `responses={...}` (`ErrorResponse` bilan) yoz.
   - Agar Telegram xabarnoma kerak bo‘lsa, `commit()` dan keyin `background_tasks.add_task(..., obj.id)` orqali ula.
   - Router `app/main.py` ga `/api/v1` prefiksi va to‘g‘ri `tags` bilan ulanganini tekshir.

5. **Avtomatik testlar (`tests/`):**
   - Muvaffaqiyatli holat (status + response maydonlari).
   - Har bir biznes xato kodi (status + `code` maydoni).
   - Ruxsat testlari: tokensiz (`401`), noto‘g‘ri rol (`403`), begona resurs (`404`).
   - Validatsiya xatosi (`422`).

6. **Tekshirish:**
   - `ruff check .`
   - `pytest tests/test_<modul>.py -v`
   - Foydalanuvchiga Swagger `/docs` orqali qo‘lda sinash uchun qisqa yo‘riqnoma (request body misoli bilan) ber.
