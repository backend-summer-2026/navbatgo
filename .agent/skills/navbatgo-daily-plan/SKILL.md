---
name: navbatgo-daily-plan
description: >-
  NavbatGo 7 kunlik rejasining (PLAN.md) aniq bir kunini bajarish so‘ralganda
  ("1-kunni boshla", "4-kun ishini qilamiz", "keyingi kun", "endi nima qilamiz")
  ishlatiladi.
  (keywords: daily plan, day N, next task, roadmap, PLAN.md)
---

# NavbatGo — kunlik ish rejasi ijrochisi

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limiga qat’iy rioya qil: avval faqat o‘qish amallarini bajar, to‘liq reja tuzib foydalanuvchi tasdig‘ini ol. **Aniq tasdiqsiz hech qanday fayl yaratma va o‘zgartiruvchi buyruq ishlatma.**

## Ishlash tartibi

1. **Holatni aniqlash:**
   - `PLAN.md`, `.agent/context/progress.md` va `.agent/context/decisions.md` fayllarini o‘qi.
   - Agar foydalanuvchi aniq kunni aytmagan bo‘lsa (“keyingi kun”, “davom etamiz”), `progress.md` va `PLAN.md` dagi bajarilmagan checkbox’lar bo‘yicha keyingi kunni aniqla.
   - Oldingi kunning qabul mezonlari chala qolmaganini tekshir.

2. **Kun topshirig‘ini o‘qish:**
   - `PLAN.md` va [daily-plan.md](./references/daily-plan.md) dan shu kunning branch nomi, checkbox (commit) vazifalari, yaratiladigan fayllar, qabul mezonlari va `README.md` bo‘limlarini ol.
   - Zarur bo‘lsa `README.md` ning tegishli bo‘limlarini ham o‘qi.

3. **To‘liq kun rejasini taqdim etish (tasdiq olish):**
   Rejani `000-approval-gates.md` A-bo‘limi formatida yoz:
   - **Maqsad** (kun raqami + `README.md` § havolalari)
   - **Qadamlar** (4–8 ta aniq bosqich, har birida qisqa “nega shunday?” izohi)
   - **Fayllar** (yaratiladigan / o‘zgartiriladigan)
   - **Buyruqlar** (branch yaratish, o‘rnatish, migratsiya, test)
   - **Tekshirish** (shu kunning qabul mezonlari)
   - **README’dan tashqari narsalar** (“Yo‘q” yoki B-bo‘lim formati)
   - Oxirida: *“Shu reja bo‘yicha boshlaymi?”*

4. **Tasdiqdan keyingi ijro:**
   - Har bir qadamda tegishli ixtisoslashgan skill’ni qo‘lla:
     - Model o‘zgarsa → `alembic-migration`
     - Endpoint qo‘shilsa → `add-endpoint`
     - Slot/ish vaqti → `slot-generation`
     - Band qilish/statuslar → `booking-logic`
     - Telegram/eslatma → `telegram-integration`
     - Testlar → `write-tests`
     - Deploy → `deploy`
   - Kichik bosqichma-bosqich ishla va muhim joylarda “nega shunday?” izohini ber (`11-ai-collaboration.md`).

5. **Kun yakuni tekshiruvi:**
   Loyiha bosqichiga mos barcha tekshiruvlarni ishga tushir:
   - `ruff check .` (agar `ruff` o‘rnatilgan bo‘lsa)
   - `alembic upgrade head` (1-kundan boshlab)
   - `pytest -v` (testlar mavjud bo‘lsa)
   - `uvicorn app.main:app` ishga tushishi va `/health` / `/docs` tekshiruvi (kerak bo‘lsa foydalanuvchiga qisqa yo‘riqnoma ber).

6. **Hisobot, commit taklifi va xotirani yangilash:**
   - `000-approval-gates.md` D-bo‘limi bo‘yicha yakuniy hisobot ber.
   - `PLAN.md` dagi har bir bajarilgan checkbox’ni (`- [x]`) belgilab bor va `10-git-and-secrets.md` formatida atomar commit’larni taklif qil (o‘zing `git push` qilma).
   - `.agent/context/progress.md` ni yangila (joriy kun, branch, bajarilganlar, keyingi kun).
