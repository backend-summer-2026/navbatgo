---
trigger: always_on
---

# Til siyosati

Bu qoida loyiha va muloqotda qaysi matn qaysi tilda yozilishini aniq belgilaydi. Agent til tanlashda taxmin qilmaydi.

## Asosiy tamoyil — “Kim o‘qiydi?”

- **Odam o‘qiydi** (foydalanuvchi, mijoz, frontend developer, mentor) → **o‘zbekcha**.
- **Mashina yoki developer asbobi o‘qiydi** (Python interpreter, PostgreSQL, log tizimi, git, `.env`) → **inglizcha**.
- Quyidagi jadvalda uchramagan holatda agent shu tamoyil bo‘yicha qaror qiladi; baribir noaniq bo‘lsa, foydalanuvchidan so‘raydi.

## Loyihada tillar taqsimoti

| Narsa | Til | Misol (`README.md` dan) |
| --- | --- | --- |
| Agent javoblari, rejalar, tushuntirishlar, hisobotlar | **O‘zbek** | “Shu reja bo‘yicha boshlaymi?” |
| Python identifikatorlari: o‘zgaruvchi, funksiya, klass, fayl va papka nomlari | **Ingliz** | `booking_service.py`, `get_current_provider` |
| DB jadval va ustun nomlari, Enum qiymatlari | **Ingliz** | `time_slots`, `status = "pending"` |
| API yo‘llari (path) va JSON maydon nomlari | **Ingliz** | `/api/v1/appointments`, `time_slot_id` |
| Biznes xato `code` qiymati | **Ingliz** (`snake_case`) | `slot_not_available` |
| Biznes xato `detail` (foydalanuvchiga ko‘rinadigan matn) | **O‘zbek** | “Bu vaqt allaqachon band qilingan.” |
| `HTTPException(detail=...)` xabarlari | **O‘zbek** | “Bu amal uchun ruxsat yo‘q.” |
| Swagger `summary`, `description`, misollar | **O‘zbek** | “Navbat band qilish” |
| Docstring va kod izohlari | **O‘zbek** | `"""Tokenni tekshiradi va foydalanuvchini qaytaradi."""` |
| Telegram bot xabarlari (T1–T4, `/start` javobi) | **O‘zbek** | “✅ Navbatingiz tasdiqlandi!” |
| Log xabarlari (`logger.info/warning/error`) | **Ingliz** | `logger.warning("Telegram sendMessage failed: chat_id=%s, error=%s", chat_id, exc)` |
| Commit xabari | Turi **ingliz**, matni **o‘zbek** | `feat: slot generatsiyasi endpointi qo‘shildi` |
| Branch nomlari | **Ingliz** | `feature/booking` |
| Test funksiya nomlari | **Ingliz** | `test_book_taken_slot_returns_409` |
| `.env` kalitlari | **Ingliz** (`UPPER_CASE`) | `REMINDER_MINUTES_BEFORE` |
| Yakuniy `README.md`, `progress.md`, `decisions.md` | **O‘zbek** | — |

## Texnik atamalar va imlo

- Keng tarqalgan texnik atamalar asl inglizcha shaklida ishlatiladi (`endpoint`, `migration`, `commit`, `fixture`, `timezone`, `FOR UPDATE`, `partial index`) — sun’iy tarjima qilinmaydi.
- Yozuv faqat **o‘zbek lotin alifbosi**da bo‘ladi; kirill ishlatilmaydi.
- `o‘`, `g‘` harflari va tutuq belgisi uchun `README.md` dagi kabi `‘` (U+2018) va `’` (U+2019) belgilari ishlatiladi.

## Qat’iy taqiq

- Foydalanuvchi aniq so‘ramaguncha agent javobni, rejani yoki foydalanuvchiga ko‘rinadigan matnni ingliz yoki rus tilida yozmaydi.
- Python traceback, terminal xatosi yoki log inglizcha chiqsa, uni asl holicha ko‘rsatadi va **o‘zbek tilida** tushuntiradi.
- Kod, log yoki terminal chiqishi inglizcha bo‘lgani — agent javobini inglizcha yozishga sabab **emas**.
