# 🎓 Kafedra Smart-Murojaat — Ishga tushirish va Himoya Qo'llanmasi

Ushbu loyiha barcha 5 ta baholash mezoni (100 ball) talablariga to'liq javob beradigan qilib tayyorlandi.

## 1. AI Tahlil (NLP) — 25 ball
- **Fayllar:** `dataset.csv`, `train_model.py`
- **Yangiliklar:**
  - `dataset.csv` **140 ta** o'zbek, rus va ingliz tillaridagi muvozanatli murojaatlar bilan kengaytirildi.
  - `train_model.py` endi `LogisticRegression` va `train_test_split` (80/20) yordamida 3 ta modelni (`Bo'lim`, `Hissiyot`, `Muhimlik`) sinovdan o'tkazib, **Accuracy** va **Classification Report** natijasini chiqaradi hamda `.pkl` fayllarni yangilaydi.
- **Ishga tushirish (Windows / Kompyuteringizda):**
  ```bash
  python train_model.py
  ```

## 2. Telegram Bot — 20 ball
- **Fayl:** `bot.py`
- **Imkoniyatlar:**
  - Qulay menyu tugmalari (`📝 Murojaat yuborish`, `🔍 Murojaat holati`, `❓ FAQ`, `🏢 Kafedra ichki ishlari`, `ℹ️ Yordam`).
  - `/holat` buyrug'i Google Sheets bazasidan aynan shu talabaning murojaatlari, ID, mas'ul, muddat va holatini real vaqtda olib ko'rsatadi.
  - **Himoya:** Stiker, rasm, ovozli xabar, juda qisqa (`< 8` belgi), faqat raqam/belgi va spam (ketma-ket 5 soniyadan tez) xabarlarni bloklaydi.
- **Ishga tushirish:**
  ```bash
  python bot.py
  ```

## 3. Google Sheets + Google Apps Script — 20 ball
- **Fayl:** `Code.gs`
- **Sozlash tartibi:**
  1. Google Sheets jadvalingizda **Extensions → Apps Script** bo'limini oching.
  2. `Code.gs` faylidagi kodni to'liq ko'chirib joylang va saqlang (`Ctrl+S`).
  3. **Deploy → Manage deployments → Edit (qalamcha) → New version → Deploy** qiling (Access: *Anyone*).
  4. **Avtomatik bildirishnoma uchun Trigger ulash (MUHIM!):**
     - Chap menyudan **Triggers (Soat belgisi)** bo'limiga kiring.
     - **+ Add Trigger** tugmasini bosing:
       - Function: `onEditTrigger`
       - Event source: `From spreadsheet`
       - Event type: `On edit`
     - **Save** qiling va ruxsat bering. Endi Google Sheets jadvalida `Holat` ustunini o'zgartirsangiz, talabaga Telegramda avtomatik xabar boradi!

## 4. Web Admin Panel (GitHub Pages) — 20 ball
- **Fayl:** `index.html`
- **Imkoniyatlar:**
  - Real-vaqtli KPI kartochkalar (Jami, Shoshilinch, Salbiy hissiyot, Hal qilingan %).
  - **Chart.js** grafiklari (Bo'limlar kesimida Doughnut, Hissiyotlar Bar grafigi).
  - Shoshilinch murojaatlar uchun alohida ogohlantirish banneri va qizil hoshiyali qatorlar.
  - Qidiruv, 4 ta filtr, CSV eksport, shuningdek **to'g'ridan-to'g'ri Web-paneldan holatni o'zgartirish va talabaga xabar yuborish** modali.
- **GitHub Pagesga joylash:** `index.html` faylini GitHub repozitoriyangizga yuklang (`Settings → Pages → Branch: main → Save`).

## 5. Bonus funksiyalar — 15 ball
- Botda va Web-panelda **FAQ (Tez-tez so'raladigan savollar)** va **Kafedra ichki ishlari** bo'limlari qo'shilgan.
- Shuningdek, Google Sheetsda `Ichki_ishlar` nomli varaq ochib (`Sarlavha | Mas'ul | Muddat | Holat` ustunlari bilan), kafedra rejalarini dinamik boshqarishingiz mumkin.
