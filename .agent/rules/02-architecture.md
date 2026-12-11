---
trigger: always_on
---

# Loyiha arxitekturasi va qatlamlar qoidasi

## Papka tuzilmasi (`README.md` §16)

Yangi fayllar faqat shu tuzilmaga muvofiq joylashtiriladi:

```text
navbatgo/
├── app/
│   ├── main.py                  # FastAPI app, CORS, router’lar, exception handler, /health
│   ├── core/
│   │   ├── config.py            # pydantic-settings
│   │   ├── database.py          # engine, SessionLocal, Base, get_db
│   │   ├── security.py          # parol hash (pwdlib), JWT (PyJWT)
│   │   ├── exceptions.py        # BusinessError
│   │   └── time.py              # now() helper (timezone-aware, testda monkeypatch uchun)
│   ├── models/                  # user, provider, service, working_hours, time_slot, appointment
│   ├── schemas/                 # auth, user, provider, service, working_hours, time_slot, appointment, common
│   ├── api/
│   │   ├── deps.py              # get_current_user, require_role, get_current_provider
│   │   └── v1/                  # auth, provider, catalog, appointments, telegram
│   ├── services/                # booking_service, slot_service, provider_service
│   ├── notifications/           # telegram.py (httpx), messages.py (matn formatlash)
│   └── jobs/                    # send_reminders.py
├── alembic/
│   ├── env.py
│   └── versions/
├── bot/                         # main.py, handlers.py, api_client.py
├── tests/                       # conftest.py, test_auth, test_provider, test_slots, test_booking, test_permissions, ...
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Qatlamlar mas’uliyati (qat’iy ajratish)

| Qatlam | Vazifasi | Nima BO‘LMASLIGI kerak |
| --- | --- | --- |
| `app/models/` | SQLAlchemy jadvallar, relationship’lar, constraint’lar, index’lar | Biznes logika, HTTP |
| `app/schemas/` | Kirish validatsiyasi va javob shakli (Pydantic v2) | DB so‘rovlari, biznes tranzaksiyalar |
| `app/services/` | Biznes qoidalar (BR-1…BR-17), tranzaksiyalar, lock’lar | `Request`, `HTTPException`, `JSONResponse`, `BackgroundTasks` |
| `app/api/` | HTTP so‘rovni qabul qilish, `Depends`, servisni chaqirish, `BackgroundTasks` ulash | 50 qatorli biznes logika, murakkab DB tranzaksiyalari |

## Majburiy arxitektura qoidalari

1. **`BusinessError` orqali xato:** servis qatlami hech qachon `HTTPException` tashlamaydi — faqat `BusinessError(code, message, status_code)` tashlaydi. `app/main.py` dagi global exception handler uni `{"detail": exc.message, "code": exc.code}` JSON javobiga aylantiradi. Shunda servislarni bot yoki cron skriptdan ham chaqirish mumkin.
2. **Nomlarni adashtirma:** `app/services/` — biznes logika moduli; `app/models/service.py` — `Service` ORM modeli.
3. **Alohida kirish/chiqish sxemalari:** `XCreate`, `XUpdate`, `XRead` har doim alohida yoziladi. Har bir endpointda `response_model` ko‘rsatiladi (`hashed_password` hech qachon chiqib ketmasligi uchun).
4. **Prefiks va tag’lar:** barcha API router’lar `/api/v1` prefiksi bilan ulanadi va Swagger tag’lariga ega: `Auth`, `Provider`, `Catalog`, `Appointments`, `Telegram`.
5. **Telegram izolyatsiyasi:**
   - Telegram Bot API chaqiruvlari (`httpx`) faqat `app/notifications/telegram.py` ichida.
   - Xabar matnlarini yasash alohida funksiyalarda (`app/notifications/messages.py`) — testlash oson.
   - `bot/` jarayoni ma’lumotlar bazasiga **to‘g‘ridan-to‘g‘ri ulanmaydi** — faqat backend REST API orqali ishlaydi.
6. **N+1 so‘rovlardan saqlanish:** ro‘yxat va bog‘langan obyektlarni qaytaruvchi so‘rovlarda `selectinload()` yoki `joinedload()` ishlatiladi.
