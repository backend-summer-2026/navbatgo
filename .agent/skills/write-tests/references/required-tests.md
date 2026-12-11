# Majburiy test holatlari ro‘yxati (`README.md` §19)

Jami: **32 ta majburiy test** + **1 ta bonus parallel band qilish testi**.

## 1. Auth (`tests/test_auth.py`) — 5 ta
- [ ] `test_register_client_and_provider_returns_201` — `client` va `provider` sifatida ro‘yxatdan o‘tish (`hashed_password` qaytmaydi)
- [ ] `test_register_with_admin_role_returns_422` — `role="admin"` rad etiladi (`422`)
- [ ] `test_register_duplicate_email_returns_409` — mavjud email bilan qayta ro‘yxatdan o‘tib bo‘lmaydi
- [ ] `test_login_wrong_password_returns_401` — noto‘g‘ri parol bilan login (`401`)
- [ ] `test_protected_endpoint_without_token_returns_401` — tokensiz himoyalangan endpoint (`401`)

## 2. Provider (`tests/test_provider.py` + `tests/test_permissions.py`) — 5 ta
- [ ] `test_create_provider_profile_twice_returns_409` — profil bir marta, ikkinchisi `409 profile_exists`
- [ ] `test_create_service_without_profile_returns_400` — profilsiz xizmat qo‘shib bo‘lmaydi (`400 profile_required`, BR-17)
- [ ] `test_client_cannot_call_provider_endpoint_returns_403` — client provider endpointini chaqira olmaydi (`403`)
- [ ] `test_provider_cannot_edit_other_provider_service_returns_404` — begona provider xizmatini tahrirlab bo‘lmaydi (`404`, BR-2)
- [ ] `test_working_hours_end_before_start_returns_422` — `end_time <= start_time` rad etiladi (BR-16)

## 3. Slotlar (`tests/test_slots.py`) — 5 ta
- [ ] `test_generate_slots_creates_expected_count` — ish vaqtiga mos to‘g‘ri sonli slot yaratiladi
- [ ] `test_generate_slots_skips_day_off` — dam olish kunida slot yaratilmaydi
- [ ] `test_generate_slots_is_idempotent` — generatsiyani qayta chaqirish takroriy slot yaratmaydi (`created == 0`)
- [ ] `test_create_overlapping_slot_returns_409` — kesishadigan slotni qo‘lda yaratib bo‘lmaydi (`409 slot_overlap`, BR-13)
- [ ] `test_delete_booked_slot_returns_409` — `booked` slotni o‘chirib bo‘lmaydi (`409 slot_booked`, BR-14)

## 4. Band qilish (`tests/test_booking.py`) — 8 ta
- [ ] `test_book_available_slot_returns_201_and_marks_booked` — mijoz band qiladi, slot `booked` bo‘ladi
- [ ] `test_book_already_booked_slot_returns_409` — ikkinchi mijoz band qila olmaydi (`409 slot_not_available`, BR-1)
- [ ] `test_booked_slot_hidden_from_public_slots` — band slot `GET /providers/{id}/slots` da ko‘rinmaydi (BR-4)
- [ ] `test_book_past_slot_returns_400` — o‘tgan slotni band qilib bo‘lmaydi (`400 slot_in_past`, BR-6)
- [ ] `test_book_slot_with_other_provider_service_returns_400` — boshqa provider xizmati (`400 slot_service_mismatch`, BR-7)
- [ ] `test_book_inactive_service_returns_400` — nofaol xizmat (`400 service_inactive`, BR-9)
- [ ] `test_appointment_preserves_service_name_and_price_snapshot` — keyin xizmat narxi o‘zgarsa ham navbat narxi o‘zgarmaydi (BR-12)
- [ ] `test_provider_cannot_book_appointment_returns_403` — provider navbat band qila olmaydi (`403`)

## 5. Status va bekor qilish (`tests/test_booking.py` + `tests/test_permissions.py`) — 6 ta
- [ ] `test_provider_confirms_pending_appointment` — `pending` → `confirmed`
- [ ] `test_confirm_cancelled_appointment_returns_409` — `cancelled` ni tasdiqlab bo‘lmaydi (`409 invalid_status_transition`, BR-11)
- [ ] `test_client_cancels_appointment_releases_future_slot` — bekor qilganda kelajak slot `available` ga qaytadi (BR-10)
- [ ] `test_client_cannot_cancel_other_client_appointment_returns_404` — begona navbat (`404`, BR-3)
- [ ] `test_cancelled_appointment_remains_in_history` — `GET /appointments/my?status=cancelled` da saqlanadi (BR-5)
- [ ] `test_slot_can_be_rebooked_after_cancellation` — bekor qilingandan keyin boshqa mijoz band qila oladi (partial index testi)

## 6. Telegram va eslatmalar (`tests/test_telegram.py`) — 3 ta
- [ ] `test_telegram_error_does_not_fail_booking` — Telegram xatosi band qilishni buzmaydi
- [ ] `test_telegram_confirm_invalid_secret_returns_401_or_403` — noto‘g‘ri `X-Bot-Secret` rad etiladi
- [ ] `test_reminders_sent_only_for_confirmed_and_only_once` — eslatma faqat `confirmed` ga va faqat 1 marta (T4)

## 7. Bonus (+ballar)
- [ ] `test_concurrent_booking_allows_only_one_success` — 2 parallel thread bitta slotga → bittasi `201`, ikkinchisi `409`
