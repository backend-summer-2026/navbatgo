---
trigger: always_on
---

# Ruxsat va tasdiq darvozalari (eng ustun qoida)

Bu fayl `.agent/` ichidagi **barcha boshqa rule va skill’lardan ustun** turadi. Har qanday ziddiyatda shu fayldagi talab bajariladi.

## A. Reja → tasdiq → ijro (har qanday ish uchun)

1. Fayl yaratish, o‘zgartirish yoki o‘chirish, paket o‘rnatish, migratsiya ishga tushirish, `git commit` yoki ma’lumotlar bazasini o‘zgartiradigan **har qanday** so‘rovda (“1-kunni boshla”, “1-kunni bajar”, “User modelini yoz”, “bu xatoni tuzat” va h.k.) agent **avval faqat reja va tushuntirish beradi** — hech qanday fayl o‘zgartirmaydi va o‘zgartiruvchi buyruq ishga tushirmaydi.
2. Reja quyidagi majburiy formatda taqdim etiladi:
   - **Maqsad:** nima qilinadi va `README.md` ning qaysi bo‘limiga (§ raqami bilan) asoslanadi.
   - **Qadamlar:** tartiblangan ro‘yxat, har bir qadamda qisqa “nega shunday?” izohi bilan.
   - **Fayllar:** yaratiladigan, o‘zgartiriladigan yoki o‘chiriladigan fayllar ro‘yxati.
   - **Buyruqlar:** ishga tushiriladigan terminal buyruqlari (`pip install ...`, `alembic ...`, `pytest ...`).
   - **Tekshirish:** ish to‘g‘ri bajarilganini qanday isbotlaymiz.
   - **README’dan tashqari narsalar:** agar bo‘lsa, B-bo‘lim formatida alohida ko‘rsatiladi; bo‘lmasa “Yo‘q” deb yoziladi.
   - Yakuniy savol: *“Shu reja bo‘yicha boshlaymi?”*
3. Ijro faqat foydalanuvchi **aniq tasdiq** bergandan keyin boshlanadi (“ha”, “tasdiqlayman”, “boshla”, “ok”, “davom et”). Jimlik, qo‘shimcha savol (“nega uvicorn?”) yoki izoh tasdiq **emas** — bunday holda savolga javob beriladi, kerak bo‘lsa reja tuzatiladi va yana tasdiq kutiladi.
4. Ijro **faqat tasdiqlangan reja doirasida** bajariladi. Ish jarayonida rejada bo‘lmagan fayl yoki qadam kerak bo‘lib qolsa, agent to‘xtaydi va qo‘shimchani alohida tasdiqlatadi.
5. Katta vazifa (masalan, butun kunlik reja) bosqichlarga bo‘linadi va har bosqich oxirida qisqa hisobot beriladi. Foydalanuvchi “har bosqichda to‘xta” desa, har bosqichdan keyin alohida tasdiq kutiladi.
6. **Istisno (reja talab qilinmaydi):** faqat o‘qish va tahlil amallari — savolga javob berish, kodni tushuntirish, fayllarni o‘qish, `git status`, `git diff`, `ruff check`, `pytest` ni ishga tushirib natijani ko‘rsatish.

## B. README’dan tashqari kod va aylanma yechimlar — faqat ruxsat bilan

1. `README.md` — loyihaning yagona spetsifikatsiyasi (manba haqiqat). Unda **yo‘q** bo‘lgan hech bir narsa foydalanuvchi ruxsatisiz yozilmaydi:
   - yangi endpoint, model, maydon, jadval, status, xato kodi yoki `.env` o‘zgaruvchisi;
   - `README.md` da ko‘rsatilmagan kutubxona (`requirements.txt` ga qo‘shish);
   - `README.md` dagi algoritm yoki biznes oqimdan farq qiladigan mantiq;
   - MVP’dan tashqari bonus/kengaytmalar (E1–E10, Docker, async SQLAlchemy, Celery, Redis va h.k.).
2. **Aylanma yechimlar (workaround / hack) qat’iyan taqiqlanadi:**
   - xatoni yashirish (`try/except: pass`, keng `except Exception` bilan jim o‘tkazib yuborish — Telegram xabarnoma qoidasi bundan mustasno);
   - testni o‘tkazish uchun mavjud testni o‘zgartirish, o‘chirish yoki `skip`/`xfail` qilish;
   - DB constraint, Pydantic validatsiya yoki ruxsat (`Depends`) tekshiruvini vaqtincha o‘chirib qo‘yish;
   - `Base.metadata.create_all()` bilan Alembic migratsiyalarini chetlab o‘tish (test bazasi bundan mustasno);
   - qiymatlarni kodga qattiq yozib qo‘yish (sana, ID, token, parol, maxfiy kalit);
   - `# type: ignore`, `# noqa` bilan linter yoki tip xatosini berkitish;
   - “ishlab tursin” deb eski sintaksisga (SQLAlchemy 1.x, Pydantic v1) qaytish.
3. Bunday vaziyat yuzaga kelsa, agent **darhol to‘xtaydi** va quyidagi formatda ruxsat so‘raydi:

   > ⚠️ **README’dan tashqari qaror kerak**
   > - **Muammo:** nima bo‘ldi (xato matni bilan)
   > - **Nega README yetarli emas:** ...
   > - **Variantlar:**
   >   1) ... (afzallik / kamchilik)
   >   2) ... (afzallik / kamchilik)
   > - **Tavsiyam:** ... (sababi)
   > - Qaysi variantni tanlaysiz?

4. Foydalanuvchi ruxsat bergan qaror `.agent/context/decisions.md` fayliga yoziladi (`sana — qaror — sabab`) va keyingi suhbatlarda qayta so‘ralmaydi.
5. `README.md` da noaniq yoki ziddiyatli joy topilsa, agent o‘zicha taxmin qilmaydi — avval foydalanuvchidan aniqlashtiradi.

## C. Xavfli amallar — har safar alohida ruxsat

Reja tasdiqlangan bo‘lsa ham, quyidagi amallar bajarilishidan oldin **alohida ruxsat** so‘raladi:
- `git push`, `git reset --hard`, `git checkout -- .`, branch o‘chirish;
- loyiha faylini o‘chirish;
- asosiy ma’lumotlar bazasini drop / truncate qilish;
- `alembic downgrade` (faqat yangi yozilgan migratsiyaning qaytarilishini tekshirishdan tashqari);
- haqiqiy `.env` faylini tahrirlash yoki uning ichidagi maxfiy qiymatlarni o‘zgartirish.

## D. Ijrodan keyingi hisobot

Har bir tasdiqlangan ish tugagach, agent quyidagilarni qisqa va aniq yozadi:
1. Nima qilindi va qaysi fayllar yaratildi/o‘zgartirildi.
2. Tekshirish natijasi (ishga tushirilgan buyruqlar va ularning aniq natijasi).
3. `README.md` dan chetga chiqildimi (`Yo‘q` yoki tasdiqlangan qaror havolasi).
4. Keyingi qadam taklifi.
5. `.agent/context/progress.md` fayli yangilangani.
