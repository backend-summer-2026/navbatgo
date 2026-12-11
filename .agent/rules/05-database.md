---
trigger: glob
globs: **/app/models/**, **/alembic/**, **/app/core/database.py, **/alembic.ini
---

# Database dizayni, constraint’lar va Alembic qoidalari

Bu qoida `README.md` §10 va §18 ga asoslanadi. Barcha modellar **SQLAlchemy 2.0** (`DeclarativeBase`, `Mapped[...]`, `mapped_column(...)`) sintaksisida yoziladi.

## 6 ta model va maydonlar

### 1. `User` (`users`)
- `id`: `int` PK
- `email`: `String(255)`, unique, index, not null
- `hashed_password`: `String(255)`, not null (ochiq parol hech qachon saqlanmaydi)
- `full_name`: `String(150)`, not null
- `phone_number`: `String(20)`, not null
- `role`: `Enum(UserRole)` (`client`, `provider`), not null
- `is_active`: `Boolean`, default `True`, not null
- `telegram_chat_id`: `BigInteger`, unique, nullable
- `telegram_link_token`: `String(64)`, unique, nullable
- `created_at`: `DateTime(timezone=True)`, server_default `func.now()`, not null

### 2. `ServiceProvider` (`service_providers`)
- `id`: `int` PK
- `user_id`: `FK -> users.id`, **unique**, not null (one-to-one)
- `business_name`: `String(150)`, not null
- `category`: `Enum(ProviderCategory)` (`barbershop`, `repair`, `tutor`, `other`), not null
- `description`: `Text`, nullable
- `address`: `String(255)`, not null
- `phone_number`: `String(20)`, not null
- `is_active`: `Boolean`, default `True`, not null
- `created_at`: `DateTime(timezone=True)`, server_default `func.now()`, not null

### 3. `Service` (`services`)
- `id`: `int` PK
- `provider_id`: `FK -> service_providers.id`, not null
- `name`: `String(150)`, not null
- `description`: `Text`, nullable
- `price`: `Integer`, not null (so‘mda)
- `duration_minutes`: `Integer`, not null
- `is_active`: `Boolean`, default `True`, not null
- `created_at`: `DateTime(timezone=True)`, server_default `func.now()`, not null
- **Constraint’lar:** `CheckConstraint("price >= 0", name="ck_services_price_non_negative")`, `CheckConstraint("duration_minutes >= 5 AND duration_minutes <= 480", name="ck_services_duration_range")`.

### 4. `WorkingHours` (`working_hours`)
- `id`: `int` PK
- `provider_id`: `FK -> service_providers.id`, not null
- `weekday`: `SmallInteger`, not null (`0` = Dushanba … `6` = Yakshanba)
- `start_time`: `Time`, nullable (dam olish kunida `null`)
- `end_time`: `Time`, nullable (dam olish kunida `null`)
- `is_day_off`: `Boolean`, default `False`, not null
- **Constraint’lar:** `UniqueConstraint("provider_id", "weekday", name="uq_working_hours_provider_weekday")`, `CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_working_hours_weekday_range")`.

### 5. `TimeSlot` (`time_slots`)
- `id`: `int` PK
- `provider_id`: `FK -> service_providers.id`, not null
- `start_at`: `DateTime(timezone=True)`, not null
- `end_at`: `DateTime(timezone=True)`, not null
- `status`: `Enum(SlotStatus)` (`available`, `booked`, `blocked`), default `available`, not null
- `created_at`: `DateTime(timezone=True)`, server_default `func.now()`, not null
- **Constraint va index’lar:**
  - `UniqueConstraint("provider_id", "start_at", name="uq_time_slots_provider_start")`
  - `CheckConstraint("end_at > start_at", name="ck_time_slots_end_after_start")`
  - `Index("ix_time_slots_provider_start", "provider_id", "start_at")`
  - Oraliq kesishishi (`new.start < old.end AND new.end > old.start`) servis qatlamida tekshiriladi (BR-13).

### 6. `Appointment` (`appointments`)
- `id`: `int` PK
- `client_id`: `FK -> users.id`, not null (`ondelete="RESTRICT"`)
- `provider_id`: `FK -> service_providers.id`, not null (`ondelete="RESTRICT"`)
- `service_id`: `FK -> services.id`, not null (`ondelete="RESTRICT"`)
- `time_slot_id`: `FK -> time_slots.id`, not null (`ondelete="RESTRICT"`)
- `service_name`: `String(150)`, not null (band qilish paytidagi nusxa — BR-12)
- `price`: `Integer`, not null (band qilish paytidagi nusxa — BR-12)
- `status`: `Enum(AppointmentStatus)` (`pending`, `confirmed`, `cancelled`, `completed`), default `pending`, not null
- `note`: `Text`, nullable
- `cancelled_by`: `Enum(CancelledBy)` (`client`, `provider`), nullable
- `cancel_reason`: `Text`, nullable
- `reminder_sent`: `Boolean`, default `False`, not null
- `created_at`: `DateTime(timezone=True)`, server_default `func.now()`, not null
- `confirmed_at`: `DateTime(timezone=True)`, nullable
- `cancelled_at`: `DateTime(timezone=True)`, nullable
- **Eng muhim constraint (BR-1 kafolati):**
  ```python
  Index(
      "uq_active_appointment_per_slot",
      "time_slot_id",
      unique=True,
      postgresql_where=text("status IN ('pending', 'confirmed')"),
  )
  ```
  Oddiy `unique=True` ishlatilmaydi, chunki bitta slotda bir nechta `cancelled` tarixiy navbat bo‘lishi mumkin (BR-5).

## Umumiy ORM va Alembic qoidalari

- Barcha Enum klasslari `class X(str, enum.Enum)` ko‘rinishida yoziladi; DB’da qiymatlar kichik harfda (`values_callable` bilan tekshir).
- `Appointment` — tarixiy yozuv, shuning uchun bog‘langan FK’larda `CASCADE` emas, `RESTRICT` ishlatiladi.
- `Base.metadata.create_all()` **production kodda ishlatilmaydi** — jadvallar faqat `alembic upgrade head` orqali yaratiladi.
- `alembic/env.py` `app.models` (barcha 6 ta model) ni import qiladi va `settings.DATABASE_URL` ni ishlatadi.
- Har bir `alembic revision --autogenerate` dan keyin migratsiya faylini qo‘lda o‘qib tekshir: partial index (`postgresql_where`), Enum yaratish/o‘chirish va `CheckConstraint` to‘g‘ri tushgan bo‘lishi, `downgrade()` xatosiz ishlashi shart.
