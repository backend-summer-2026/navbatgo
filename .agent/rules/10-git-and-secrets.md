---
trigger: always_on
---

# Git va maxfiy ma’lumotlar qoidalari

## Branch strategiyasi

- `main` branch har doim **ishlaydigan** (migratsiyalar va testlar o‘tadigan) holatda bo‘ladi.
- Har bir kun alohida branch’da ishlanadi (`PLAN.md` bo‘yicha 7 kun = 7 ta branch):
  `feature/day-01-setup-auth`, `feature/day-02-provider-working-hours`, `feature/day-03-slots-catalog`, `feature/day-04-booking-lifecycle`, `feature/day-05-booking-permission-tests`, `feature/day-06-telegram-reminders`, `feature/day-07-polish-deploy-defense`.
- Har kun yakunida barcha testlar va `ruff` o‘tgach branch `main` ga merge qilinadi; `PLAN.md` dagi har bir checkbox (`- [ ]`) bitta atomar commit’ga teng.

## Commit qoidalari (`README.md` §23)

- Bitta commit — bitta mantiqiy o‘zgarish. “Hamma kod bitta commit’da” taqiqlanadi.
- Modelni o‘zgartirgan commit ichida unga tegishli **Alembic migratsiya fayli ham birga** commit qilinadi.
- Format: `<type>: <o‘zbekcha qisqa tavsif>` (`feat:`, `fix:`, `test:`, `refactor:`, `docs:`, `chore:`).
  - Misol: `feat: slot generatsiyasi endpointi qo‘shildi`
  - Misol: `fix: timezone tufayli slotlar 5 soat siljib yaratilishi tuzatildi`
  - Misol: `test: band qilish biznes qoidalari uchun testlar`
- `git add` dan oldin doim `git status` tekshiriladi va nima sahnaga chiqayotgani ko‘rsatiladi.
- Agent **o‘zi `git push` qilmaydi** — commit xabarini taklif qiladi, push uchun alohida ruxsat so‘raydi (`000-approval-gates.md` C-bo‘lim).

## Maxfiy ma’lumotlar va `.gitignore`

- Quyidagilar **hech qachon** commit qilinmaydi (`.gitignore` da bo‘lishi shart):
  `.env`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.ruff_cache/`, `.vscode/`, `.idea/`, `*.db`, `*.sqlite3`.
- Haqiqiy `JWT_SECRET_KEY`, `TELEGRAM_BOT_TOKEN`, `BOT_API_SECRET`, DB parollari **faqat `.env` da** saqlanadi — kodga, testlarga, `README.md` ga yoki commit’ga yozilmaydi.
- Repozitoriyda `.env.example` doim dolzarb saqlanadi va unda faqat soxta/namunaviy qiymatlar bo‘ladi.
- Muhit o‘zgaruvchisi qo‘shilsa, `.env.example` ham birga yangilanadi.
