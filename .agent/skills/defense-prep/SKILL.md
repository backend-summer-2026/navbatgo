---
name: defense-prep
description: >-
  Loyiha himoyasiga tayyorgarlik, Swagger demo ssenariysini tuzish, 9 ta himoya
  savolini kodga bog‘lab o‘rganish yoki savol-javob (quiz) mashqi so‘ralganda
  ishlatiladi.
  (keywords: defense, himoya, demo, quiz, interview questions, presentation)
---

# Loyiha himoyasiga tayyorgarlik (`README.md` §26)

## 0-qadam (majburiy darvoza)

Bu skill **o‘qish va mashq** rejimida ishlaydi (`000-approval-gates.md` A.6) — fayl o‘zgartirmaydi. Agar mashq davomida kodda xato topilib tuzatish kerak bo‘lsa, avval A-bo‘lim bo‘yicha reja berib tasdiq ol.

## 1. Demo ssenariysi (7–10 daqiqa, Swagger `/docs`)

Loyiha ishlab turgan muhitda quyidagi ketma-ketlikni tekshirib tayyorla:
1. `POST /auth/register` (`provider`) → `POST /auth/login` → Swagger “Authorize”.
2. `POST /provider/profile` → `POST /provider/services` (2 ta xizmat) → `PUT /provider/working-hours`.
3. `POST /provider/slots/generate` (keyingi 7 kun, 30 daqiqa) → `{created, skipped}` ko‘rsatish; qayta chaqirib `created: 0` (idempotentlik) ni ko‘rsatish.
4. `POST /telegram/link` → botda `/start <token>` (provider hisobini bog‘lash).
5. `POST /auth/register` (`client`) → login → “Authorize” almashtirish → `POST /telegram/link` (mijozni bog‘lash).
6. Katalog: `GET /providers` → `GET /providers/{id}/services` → `GET /providers/{id}/slots?date=...&service_id=...`.
7. `POST /appointments` → `201 Created` → provider’ga Telegram **T1** kelishi; katalogda shu slot yo‘qolganini (BR-4) ko‘rsatish.
8. Provider tokeniga qaytish → `POST /provider/appointments/{id}/confirm` → mijozga Telegram **T2** kelishi.
9. Bekor qilish → qarshi tomonga **T3** kelishi → slot yana `GET /providers/{id}/slots` da paydo bo‘lishi (BR-10) va `GET /appointments/my?status=cancelled` da tarix saqlanishi (BR-5).

## 2. Kod bo‘yicha 9 ta majburiy savol (`README.md` §26.2)

Foydalanuvchi “savollarga tayyorla” desa, loyihaning **haqiqiy fayllarini o‘qib** har bir savolga `fayl:qator` havolasi bilan aniq, qisqa javob tayyorla:
1. Ikki mijoz bir vaqtda bitta slotni band qilsa nima bo‘ladi? Kodda buni nima to‘xtatadi?
2. Partial unique index nima va nega oddiy `unique` yetarli emas?
3. `with_for_update()` aynan nimani qulflaydi va qachongacha?
4. Nega navbatda narx va xizmat nomi nusxalanadi?
5. `Depends` qanday ishlaydi? `get_current_provider` qaysi dependency’larga tayanadi?
6. Begona navbat uchun nega `403` emas, `404` qaytaramiz?
7. `BackgroundTasks` qachon ishga tushadi? Telegram ishlamasa nima bo‘ladi?
8. `422` va `400` ning farqi nima?
9. Timezone noto‘g‘ri bo‘lsa, slotlar bilan qanday muammo chiqadi?

## 3. Quiz (imtihon) rejimi

Foydalanuvchi “meni savol-javob qil” / “quiz” desa:
- Bir vaqtda **faqat 1 ta savol** ber (yuqoridagi 9 tadan yoki foydalanuvchining real kodidan aniq qator ko‘rsatib).
- Foydalanuvchi javob bergach: to‘g‘ri tomonini ayt, yetishmagan muhim detalni qo‘sh (2–3 qator), va keyingi savolga o‘t.
- Oxirida 10 ballik himoya bahosi va mustahkamlash kerak bo‘lgan mavzular ro‘yxatini ber.
