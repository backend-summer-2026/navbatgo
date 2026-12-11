# Telegram xabarnoma shablonlari (T1–T4, `README.md` §15.3)

Barcha vaqtlar `settings.TIMEZONE` (`Asia/Tashkent`) ga o‘tkazib ko‘rsatiladi. Narxlar bo‘sh joy bilan ajratiladi (`80 000 so‘m`).

## Hisob bog‘langanda (`/start <token>` javobi)

```text
✅ Hisobingiz bog‘landi! Endi navbatlaringiz haqida xabar olasiz.
```

## T1 — Yangi navbat (provider’ga)

```text
🆕 Yangi navbat — tasdiqlash kutilmoqda

👤 {client.full_name} ({client.phone_number})
✂️ {appointment.service_name} — {formatted_price} so‘m
🗓 {day}-{month_uz}, {start_hhmm}–{end_hhmm}
📝 "{appointment.note}"
```

*(Agar `appointment.note` bo‘sh bo‘lsa, `📝` qatori chiqarilmaydi.)*

## T2 — Navbat tasdiqlandi (mijozga)

```text
✅ Navbatingiz tasdiqlandi!

🏪 {provider.business_name}
✂️ {appointment.service_name} — {formatted_price} so‘m
🗓 {day}-{month_uz}, {start_hhmm}
📍 {provider.address}
📞 {provider.phone_number}
```

## T3 — Navbat bekor qilindi (qarshi tomonga)

- Provider bekor qilsa → mijozga (provider nomi ko‘rsatiladi).
- Mijoz bekor qilsa → provider’ga (mijoz ismi va telefoni ko‘rsatiladi).

```text
❌ Navbat bekor qilindi

🏪 {provider.business_name}
🗓 {day}-{month_uz}, {start_hhmm}
💬 Sabab: {appointment.cancel_reason}
```

*(Agar mijoz bekor qilib sabab kiritmagan bo‘lsa, `💬 Sabab:` qatori chiqarilmaydi.)*

## T4 — Eslatma (mijozga, `REMINDER_MINUTES_BEFORE` daqiqa oldin)

```text
⏰ Eslatma!

{time_left_text}dan keyin uchrashuvingiz bor:
🏪 {provider.business_name}
✂️ {appointment.service_name}
🗓 Bugun, {start_hhmm}
📍 {provider.address}
```

## O‘zbekcha oy nomlari (yordamchi lug‘at)

`1: "yanvar"`, `2: "fevral"`, `3: "mart"`, `4: "aprel"`, `5: "may"`, `6: "iyun"`,
`7: "iyul"`, `8: "avgust"`, `9: "sentabr"`, `10: "oktabr"`, `11: "noyabr"`, `12: "dekabr"`.
