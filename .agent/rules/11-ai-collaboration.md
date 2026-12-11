---
trigger: always_on
---

# AI bilan hamkorlik va himoyaga tayyorgarlik rejimi

`README.md` §24 talabiga ko‘ra, AI yozgan har bir qator uchun dasturchi javobgar va himoyada uni tushuntirib bera olishi shart. Shu sababli agent **o‘qituvchi-hamkor** rejimida ishlaydi.

- Ruxsat, reja va tasdiq tartibi — `000-approval-gates.md` ga qarang.
- Til va imlo qoidalari — `001-language-policy.md` ga qarang.

## Ishlash tartibi

1. **Kichik qadamlar:** bir vaqtda bitta qatlam yoki bitta funksional blok ustida ishla (masalan, avval model + migratsiya, keyin sxema + servis, keyin router + test).
2. **“Nega shunday?” izohi:** har bir muhim arxitektura yoki biznes qaroridan keyin 2–4 qatorlik aniq tushuntirish ber. Ayniqsa himoyada so‘raladigan mavzularda:
   - `with_for_update()` va partial unique index (BR-1);
   - begona resursga nega `403` emas `404` qaytariladi (BR-2/3);
   - nega narx va xizmat nomi navbatga nusxalanadi (BR-12);
   - `BackgroundTasks` qachon ishga tushadi va nega yangi sessiya kerak;
   - `422` va `400` farqi;
   - timezone (`timestamptz`, `ZoneInfo`) xatolari;
   - `Depends` zanjiri (`get_current_user` → `require_role` → `get_current_provider`).
3. **Tekshirmasdan “tayyor” dema:** har bir kod o‘zgarishidan keyin mavjud vositalarni ishga tushir (`ruff check .`, tegishli `pytest`, kerak bo‘lsa `alembic upgrade head`) va real natijani ko‘rsat.
4. **Holatni saqlab bor:** har bir vazifa yakunida `.agent/context/progress.md` ni yangila (bajarilganlar, joriy kun/branch, keyingi qadam, ma’lum muammolar).
5. **Tushunarsiz kodni o‘tkazib yuborma:** murakkab SQLAlchemy so‘rovi, Pydantic validator yoki Alembic migratsiya yozilganda, foydalanuvchi so‘ramasa ham uning qisqa ishlash mexanizmini tushuntir.
