---
trigger: always_on
---

# Texnologiyalar va taqiqlangan sintaksis

## Tasdiqlangan stek

| Texnologiya | Maqsad |
| --- | --- |
| **Python 3.11+** | Asosiy til |
| **FastAPI** | Web framework, Swagger / OpenAPI |
| **PostgreSQL** | Asosiy va test ma’lumotlar bazasi |
| **SQLAlchemy 2.0** | ORM (`DeclarativeBase`, `Mapped`, `mapped_column`, `select()`) |
| **Alembic** | DB migratsiyalari |
| **Pydantic v2** + **pydantic-settings** | Request/Response sxemalari va `.env` konfiguratsiyasi |
| **aiogram 3.x** | Telegram bot (alohida jarayon) |
| **uvicorn[standard]** | Lokal ASGI server (`gunicorn` + `UvicornWorker` — production) |
| **psycopg[binary]** | Sync PostgreSQL drayveri |
| **PyJWT** | JWT access/refresh tokenlar |
| **pwdlib[argon2]** | Parollarni hash qilish va tekshirish |
| **httpx** | Telegram Bot API chaqiruvlari va test/bot HTTP klienti |
| **pytest** | Avtomatik testlar |
| **ruff** | Linter va formatlash |

## Yagona ijro uslubi: Sync SQLAlchemy

- Backend API’da **faqat sync SQLAlchemy** (`Session`, `sessionmaker`, oddiy `def` endpointlar) ishlatiladi.
- Sync va async (`AsyncSession`, `asyncpg`) **hech qachon aralashtirilmaydi**.
- Faqat `bot/` (aiogram 3) va FastAPI exception handler’larida `async def` ishlatilishi tabiiy, chunki ular DB sessiyasiga bevosita ulanmaydi.

## Taqiqlangan eski sintaksis (`README.md` §24.4)

AI tez-tez eski versiyalar sintaksisini yozib yuboradi — quyidagilarni **qat’iyan ishlatma**:

| ❌ Ishlatma | ✅ Ishlat |
| --- | --- |
| `session.query(Model)` | `session.scalars(select(Model).where(...))` / `session.scalar(...)` |
| `Column(Integer, nullable=False)` | `Mapped[int] = mapped_column(...)` |
| `declarative_base()` | `class Base(DeclarativeBase): pass` |
| `class Config: orm_mode = True` | `model_config = ConfigDict(from_attributes=True)` |
| `.dict()`, `.parse_obj()` | `.model_dump()`, `.model_validate()` |
| `@validator`, `@root_validator` | `@field_validator`, `@model_validator` |
| `from pydantic import BaseSettings` | `from pydantic_settings import BaseSettings` |
| `datetime.now()`, `datetime.utcnow()` | `datetime.now(timezone.utc)` (yoki `app/core/time.py` helper) |
| `Base.metadata.create_all()` (production) | `alembic upgrade head` |
| aiogram 2: `Dispatcher(bot)`, `executor` | aiogram 3: `Dispatcher()` + `Router` + `asyncio.run(dp.start_polling(bot))` |
| `passlib` / `python-jose` | `pwdlib[argon2]` / `PyJWT` |

## Yangi kutubxona qo‘shish

- Ro‘yxatda yo‘q kutubxonani o‘rnatish yoki `requirements.txt` ga qo‘shish tartibi `000-approval-gates.md` (B-bo‘lim) bo‘yicha — faqat foydalanuvchi ruxsati bilan.
- Tasdiqlangan har qanday yangi kutubxona darhol `requirements.txt` ga yoziladi.
