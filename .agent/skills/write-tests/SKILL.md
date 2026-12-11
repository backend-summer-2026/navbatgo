---
name: write-tests
description: >-
  Pytest testlari va conftest.py fixture’larini yozish, tuzatish yoki qaysi
  majburiy testlar yetishmayotganini aniqlash so‘ralganda ishlatiladi.
  (keywords: pytest, tests, conftest, fixtures, coverage, unit test, integration test)
---

# Avtomatik testlar yozish va to‘liqlikni tekshirish

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol (faqat yetishmayotgan testlarni hisoblash o‘qish amali bo‘lib, tasdiq shart emas). **Tasdiqsiz fayl o‘zgartirma.**

## Qadamlar

1. **Mavjud holatni aniqlash:**
   - [required-tests.md](./references/required-tests.md) ro‘yxatini o‘qi.
   - Agar `tests/` mavjud bo‘lsa, `pytest --collect-only -q` bilan qaysi majburiy testlar yozilgan va qaysilari yetishmayotganini solishtir.

2. **`tests/conftest.py` ni sozlash (`09-testing.md` bo‘yicha):**
   - `TEST_DATABASE_URL` ga ulanish (asosiy `DATABASE_URL` bilan bir xil emasligini `assert` bilan tekshir!).
   - Test jadvallarini yaratish (Alembic yoki test DB metadata — faqat test muhitida).
   - Har test toza holatda ishlashi (tranzaksiya rollback yoki jadvallarni tozalash).
   - `app.dependency_overrides[get_db]` bilan test sessiyasini ulash.
   - Telegram `send_message` funksiyasini `autouse` fixture orqali `monkeypatch` qilish (haqiqiy tarmoq so‘rovi ketmasin).
   - Standart fixture’lar: `db`, `client`, `client_user`, `provider_user`, `provider_profile`, `service`, `available_slot`, `auth_headers(user)`.

3. **Testlarni yozish:**
   - [required-tests.md](./references/required-tests.md) dagi barcha tegishli holatlarni yoz.
   - Har bir xato testida `assert response.status_code == ...` bilan birga `assert response.json()["code"] == "..."` ni ham tekshir.
   - Vaqt bilan bog‘liq testlarda `app/core/time.py` helper’ini `monkeypatch` qil va kelajak sanalarni dinamik hisobla.
   - Bonus parallel test (`threading.Thread` / `ThreadPoolExecutor`): bitta slotga 2 ta bir vaqtdagi so‘rov yuborib, natijalar `sorted([r1.status_code, r2.status_code]) == [201, 409]` ekanini tekshir (buning uchun alohida sessiya va haqiqiy commit talab etiladi).

4. **Ishga tushirish va tekshirish:**
   ```powershell
   pytest -v
   ruff check tests/
   ```
   - Test yiqilsa — **hech qachon** testni o‘chirma, `skip` qilma yoki shartini bo‘shashtirma; asl xatoni topib tuzat (`000-approval-gates.md` B.2).
