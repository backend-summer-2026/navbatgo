# Band qilish algoritmi va himoya izohlari (`README.md` §8.3, §26)

## Ketma-ketlik diagrammasi (Ikki parallel mijoz — race condition)

```mermaid
sequenceDiagram
    participant C1 as Mijoz A
    participant C2 as Mijoz B
    participant API as FastAPI (booking_service)
    participant DB as PostgreSQL (time_slots + appointments)

    C1->>API: POST /appointments (slot=104)
    C2->>API: POST /appointments (slot=104)
    API->>DB: [Tx A] SELECT * FROM time_slots WHERE id=104 FOR UPDATE
    DB-->>API: [Tx A] Qator qulflandi (status=available)
    API->>DB: [Tx B] SELECT * FROM time_slots WHERE id=104 FOR UPDATE
    Note over DB: Tx B kutadi, chunki 104-qator Tx A tomonidan qulflangan
    API->>DB: [Tx A] INSERT appointment (pending) + UPDATE slot (booked)
    API->>DB: [Tx A] COMMIT (qulf bo‘shadi)
    API-->>C1: 201 Created (+ BackgroundTask T1)
    DB-->>API: [Tx B] Qator qaytdi (endi status=booked!)
    API-->>C2: 409 Conflict (code="slot_not_available")
```

## Himoyada eng ko‘p so‘raladigan savollar uchun tayanch izohlar

1. **`with_for_update()` nimani va qachongacha qulflaydi?**
   - PostgreSQL’da `time_slots` jadvalidagi aynan shu bitta qatorni (`id = time_slot_id`) row-level lock bilan qulflaydi.
   - Qulf joriy DB tranzaksiyasi `COMMIT` yoki `ROLLBACK` bo‘lgunicha saqlanadi. Boshqa parallel tranzaksiya shu qatorga `FOR UPDATE` bilan kelganda kutib turadi va yangilangan `status = booked` ni ko‘radi.

2. **Nega `with_for_update()` ustiga yana partial unique index kerak?**
   - Bu **ikki qavatli himoya**: kodda kimdir `with_for_update()` ni unutsa yoki boshqa skript to‘g‘ridan-to‘g‘ri bazaga yozsa ham, PostgreSQL `uq_active_appointment_per_slot` indeksi ikkinchi faol navbatni kiritishga yo‘l qo‘ymaydi (`IntegrityError` → `409`).
   - Nega oddiy `UNIQUE(time_slot_id)` emas? Chunki bekor qilingan navbatlar o‘chirilmaydi (BR-5) va bo‘shagan slotni boshqa mijoz yana band qilishi mumkin (BR-10). Demak, bitta slotda bir nechta `cancelled` navbat bo‘lishi tabiiy, lekin `status IN ('pending', 'confirmed')` bo‘lgani faqat **bitta** bo‘lishi shart.

3. **Nega `service_name` va `price` navbat jadvaliga nusxalanadi (BR-12)?**
   - Provider ertaga "Soch olish" narxini 80 000 so‘mdan 100 000 so‘mga ko‘tarsa yoki nomini o‘zgartirsa, o‘tgan oydagi mijoz navbatining tarixiy narxi o‘zgarib ketmasligi kerak.

4. **Nega `BackgroundTasks` `commit()` dan keyin va faqat `appointment.id` bilan chaqiriladi?**
   - `commit()` dan oldin ishga tushsa, yangi sessiya bazadan navbatni topa olmasligi yoki rollback bo‘lganda yolg‘on xabar ketishi mumkin.
   - HTTP so‘rov yakunlangach FastAPI `get_db` sessiyasini yopadi — shuning uchun background task’ga yopilgan sessiya/ORM obyekti emas, faqat ID uzatiladi va task o‘z yangi sessiyasini ochadi.
