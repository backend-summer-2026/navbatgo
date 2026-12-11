---
name: new-requirement
description: >-
  MVP spetsifikatsiyasida (README.md) bo‘lmagan yangi talab, mentorning E1–E10
  qo‘shimcha topshirig‘i yoki himoya paytidagi yangi talabni xavfsiz kiritishda
  ishlatiladi.
  (keywords: new requirement, extension, E1-E10, bonus task, defense task, feature change)
---

# Yangi talab / kengaytma (E1–E10 yoki himoya topshirig‘i) kiritish

## 0-qadam (majburiy darvoza — A va B bo‘limlari)

Yangi talab ta’rifi bo‘yicha `README.md` MVP doirasidan tashqarida. Shuning uchun ishni **har doim** `000-approval-gates.md` **B-bo‘limi** (README’dan tashqari qaror, variantlar va tavsiya) + **A-bo‘limi** (to‘liq reja) bilan boshla. **Foydalanuvchi aniq tasdiqlamaguncha hech qanday faylga tegma.**

## Ishlash tartibi

1. **Talabni aniqlashtirish:**
   - Talabni o‘z so‘zing bilan 2–3 jumlada qayta ifodala.
   - Agar bu E1–E10 yoki himoya namunalaridan biri bo‘lsa, [extensions.md](./references/extensions.md) dan qisqa yo‘l xaritasini o‘qi.
   - Chegara holatlar (edge cases) noaniq bo‘lsa, reja berishdan oldin qisqa savol ber (masalan: xato kodi nima bo‘lsin? `.env` dan sozlanadimi?).

2. **Ta’sir tahlili (Impact analysis):**
   Qaysi qatlamlar o‘zgarishini aniq ko‘rsat:
   - Model (`app/models/`) va Alembic migratsiya kerakmi?
   - `.env` / `config.py` / `.env.example` o‘zgaradimi?
   - Sxemalar (`app/schemas/`) va yangi xato `code` kerakmi?
   - Qaysi mavjud BR (BR-1…BR-17) kengayadi yoki o‘zgaradi?
   - Servis (`app/services/`), router (`app/api/v1/`), bot (`bot/`), cron (`app/jobs/`) qayeri o‘zgaradi?
   - Qaysi eski testlar yangilanishi va qaysi yangi testlar qo‘shilishi kerak?

3. **Tasdiq olish va ijro:**
   - To‘liq rejani taqdim et va tasdiq ol.
   - Qatlamlar tartibida amalga oshir: model + `alembic-migration` → `config`/`.env.example` → sxema → servis → router/bot/job → testlar.

4. **Regressiya tekshiruvi va xotira:**
   - `ruff check .`
   - `pytest -v` (yangi testlar ham, **barcha eski testlar ham** yashil bo‘lishi shart — eski biznes qoidalar buzilmaganini isbotla).
   - Qabul qilingan yangi qarorni `.agent/context/decisions.md` ga va bajarilganini `.agent/context/progress.md` ga yoz.
