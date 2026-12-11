---
name: alembic-migration
description: >-
  Alembic migratsiyalarini yaratish, ko‘rib chiqish, tuzatish yoki app/models/
  ichidagi har qanday o‘zgarishdan keyin ishlatiladi.
  (keywords: alembic, migration, autogenerate, upgrade head, schema change)
---

# Alembic migratsiyalarini yaratish va tekshirish

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol. **Tasdiqsiz keyingi qadamga o‘tma.**

## Qadamlar

1. **Oldindan tekshiruv:**
   - Yangi yoki o‘zgartirilgan model `app/models/__init__.py` da import qilinganini va `alembic/env.py` `Base.metadata` ni barcha modellar yuklangan holda olayotganini tekshir. Aks holda `autogenerate` bo‘sh migratsiya yaratadi.
   - Barcha `DateTime` ustunlari `DateTime(timezone=True)` ekanini tekshir.

2. **Migratsiya yaratish:**
   ```powershell
   alembic revision --autogenerate -m "<qisqa inglizcha tavsif>"
   ```

3. **Yaratilgan migratsiya faylini majburiy o‘qish (review checklist):**
   `alembic/versions/<yangi_fayl>.py` ni to‘liq o‘qi va quyidagilarni tekshir:
   - [ ] **Partial unique index:** `uq_active_appointment_per_slot` da `unique=True` va `postgresql_where=sa.text("status IN ('pending', 'confirmed')")` aniq yozilganmi?
   - [ ] **PostgreSQL Enum’lar:** `upgrade()` da Enum turlari yaratiladimi, `downgrade()` da esa ishlatilmay qolgan Enum turlari `sa.Enum(...).drop(op.get_bind(), checkfirst=True)` bilan tozalanadimi?
   - [ ] **CheckConstraint’lar:** `price >= 0`, `duration_minutes` oralig‘i, `end_at > start_at`, `weekday` oralig‘i tushganmi?
   - [ ] **UniqueConstraint va Index’lar:** `(provider_id, weekday)`, `(provider_id, start_at)` borligi.
   - [ ] **Foreign key `ondelete`:** `appointments` jadvalidagi FK’larda `ondelete='RESTRICT'` saqlanganmi?
   - [ ] **Keraksiz `drop_table` / `drop_column`:** autogenerate adashib boshqa jadvalni o‘chirib yubormayaptimi?
   - Kamchilik bo‘lsa, migratsiya faylini qo‘lda tuzat.

4. **Qo‘llash va qaytarilishni sinash:**
   ```powershell
   alembic upgrade head
   ```
   Yangi yozilgan migratsiyaning `downgrade()` qismi ishlashini tekshirish uchun (faqat foydalanuvchi ruxsati bilan yoki test bazasida):
   ```powershell
   alembic downgrade -1
   alembic upgrade head
   ```

5. **Commit tartibi:**
   - Model o‘zgarishi va uning migratsiya fayli **bitta commit** ichida saqlanadi (`10-git-and-secrets.md`).
   - `Base.metadata.create_all()` production kodda hech qachon ishlatilmaydi.

## Ko‘p uchraydigan muammolar

- **Bo‘sh migratsiya:** `alembic/env.py` da `import app.models` yo‘q.
- **Enum’ga yangi qiymat qo‘shish:** `autogenerate` buni sezmaydi — `op.execute("ALTER TYPE ... ADD VALUE ...")` bilan qo‘lda yoziladi.
- **Partial index o‘zgarishi:** `autogenerate` `postgresql_where` dagi nozik o‘zgarishlarni noto‘g‘ri aniqlashi mumkin — qo‘lda tekshirish shart.
