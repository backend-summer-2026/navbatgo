---
trigger: glob
globs: **/app/api/**, **/app/core/security.py, **/app/api/deps.py
---

# Xavfsizlik, autentifikatsiya va ruxsatlar

Bu qoida `README.md` §14 va §15.2 ga asoslanadi.

## Parol va JWT qoidalari

- Parollar faqat `pwdlib[argon2]` orqali hash qilinadi (`hashed_password`). Ochiq parol log’ga, bazaga yoki javobga **hech qachon** tushmaydi.
- `UserRead` sxemasida `password` va `hashed_password` bo‘lmaydi; barcha endpointlarda `response_model` majburiy.
- JWT (`PyJWT`, `JWT_ALGORITHM = HS256`):
  - **Access token:** `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60), payload: `{"sub": str(user.id), "type": "access", "exp": ...}`.
  - **Refresh token:** `REFRESH_TOKEN_EXPIRE_DAYS` (default 7), payload: `{"sub": str(user.id), "type": "refresh", "exp": ...}`.
  - `get_current_user` **faqat `type == "access"`** tokenni qabul qiladi — refresh token access sifatida o‘tmasligi shart.
  - `/auth/refresh` **faqat `type == "refresh"`** tokenni qabul qiladi.
  - `user.is_active == False` bo‘lsa → `401 Unauthorized`.
- `PATCH /api/v1/auth/me` da `role` va `email` maydonlari qabul qilinmaydi va o‘zgartirilmaydi.

## Dependency zanjiri (`app/api/deps.py`)

```text
oauth2_scheme (OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login"))
  └─▶ get_current_user(token, db) -> User                 # noto‘g‘ri/yo‘q token → 401
        └─▶ require_role(*roles) -> User                  # rol mos emas → 403
              └─▶ get_current_provider(user, db) -> ServiceProvider
                                                          # profil yo‘q → 400 profile_required (BR-17)
```

Provider profilini yaratish (`POST /provider/profile`) faqat `require_role(UserRole.PROVIDER)` dan foydalanadi (`get_current_provider` emas, chunki profil hali yo‘q).

## Ruxsatlar matritsasi (`README.md` §14.1)

| Amal | Mehmon | Client | Provider |
| --- | :---: | :---: | :---: |
| Ro‘yxatdan o‘tish / login / refresh | ✅ | — | — |
| Katalog (provider, xizmat, bo‘sh slotlar) | ✅ | ✅ | ✅ |
| Navbat band qilish (`POST /appointments`) | `401` | ✅ | `403` |
| O‘z navbatlarini ko‘rish / bekor qilish (`/appointments/...`) | `401` | ✅ (faqat o‘ziniki) | `403` |
| Profil, xizmat, ish vaqti, slot boshqaruvi (`/provider/...`) | `401` | `403` | ✅ (faqat o‘ziniki) |
| Navbatni tasdiqlash / bekor qilish (`/provider/appointments/...`) | `401` | `403` | ✅ (faqat o‘ziniki) |
| Telegram bog‘lash (`POST /telegram/link`) | `401` | ✅ | ✅ |

## “Faqat o‘ziniki” qoidasi (BR-2, BR-3)

Obyektni avval `db.get()` bilan olib, keyin egasini tekshirish **taqiqlanadi** — tekshiruv unutilishi yoki ma’lumot oshkor bo‘lishi mumkin. Egasi har doim SQL `WHERE` ichida filtrlanadi:

```python
# ✅ To‘g‘ri: begona resurs umuman topilmaydi → 404
appointment = db.scalar(
    select(Appointment).where(
        Appointment.id == appointment_id,
        Appointment.provider_id == provider.id,
    )
)
```

- Begona resurs uchun `403` emas, **`404 Not Found`** qaytariladi (bunday ID mavjudligini oshkor qilmaslik uchun).

## Bot endpointi himoyasi

- `POST /api/v1/telegram/confirm` faqat `X-Bot-Secret` header orqali himoyalanadi.
- Secret tekshiruvi `secrets.compare_digest(header_secret, settings.BOT_API_SECRET)` bilan bajariladi (timing attack’dan himoya); noto‘g‘ri yoki yo‘q bo‘lsa → `401` / `403`.
