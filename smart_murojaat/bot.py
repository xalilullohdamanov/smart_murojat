import re
import time
import joblib
import requests
import telebot
from telebot import types

# ==============================================================================
# SOZLAMALAR
# ==============================================================================
TOKEN = "9278583430:AAHJnqKbBd8XKkn1wg-sRzl8ocdR154wsJ4"
APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbzfIEPzjjgLrxI_pfs6bsQ5P6-QXH-GfnARnf6YQRCio5vqAZOYpKXIdr4e5ZUdGe_b/exec"

bot = telebot.TeleBot(TOKEN)

# Anti-spam: har bir foydalanuvchi uchun oxirgi murojaat vaqti (soniyalarda)
LAST_REQUEST_TIME = {}
COOLDOWN_SECONDS = 5

# ==============================================================================
# ML MODELLARNI YUKLASH
# ==============================================================================
print("Modellar yuklanmoqda...")
try:
    vectorizer = joblib.load("vectorizer.pkl")
    model_bolim = joblib.load("model_bolim.pkl")
    model_hissiyot = joblib.load("model_hissiyot.pkl")
    model_muhimlik = joblib.load("model_muhimlik.pkl")
    print("✅ Modellar botga muvaffaqiyatli yuklandi!")
except Exception as e:
    print(f"❌ Modellarni yuklashda xatolik: {e}")
    vectorizer = model_bolim = model_hissiyot = model_muhimlik = None


# ==============================================================================
# ASOSIY MENYU (TUGMALAR)
# ==============================================================================
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("📝 Murojaat yuborish")
    btn2 = types.KeyboardButton("🔍 Murojaat holati")
    btn3 = types.KeyboardButton("❓ FAQ (Savol-javob)")
    btn4 = types.KeyboardButton("🏢 Kafedra ichki ishlari")
    btn5 = types.KeyboardButton("ℹ️ Yordam")
    markup.add(btn1, btn2, btn3, btn4, btn5)
    return markup


def faq_inline_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("📄 Ma'lumotnoma (spravka) qanday olinadi?", callback_data="faq_spravka"),
        types.InlineKeyboardButton("💰 Kontrakt va stipendiya masalalari", callback_data="faq_kontrakt"),
        types.InlineKeyboardButton("📅 Dars jadvali va auditoriyalar", callback_data="faq_jadval"),
        types.InlineKeyboardButton("🎓 Kurs ishi, amaliyot va BMI tartibi", callback_data="faq_bmi"),
        types.InlineKeyboardButton("📝 Imtihon va apellyatsiya berish", callback_data="faq_imtihon"),
    )
    return markup


FAQ_ANSWERS = {
    "faq_spravka": (
        "📄 <b>Ma'lumotnoma (spravka) olish:</b>\n"
        "O'qish joyidan ma'lumotnomani HEMIS tizimi yoki my.gov.uz orqali 1 daqiqada yuklab olishingiz mumkin. "
        "Maxsus muhrli yoki ingliz tilidagi ma'lumotnoma uchun dekanat/kafedraga murojaat yuboring (muddati: 1-3 ish kuni)."
    ),
    "faq_kontrakt": (
        "💰 <b>Kontrakt va stipendiya:</b>\n"
        "Kontrakt shartnomasi kontrakt.edu.uz portali orqali olinadi. Stipendiya kechikishi yoki to'lov kvitansiyasi "
        "tasdiqlanmasligi bo'yicha buxgalteriya va kafedra mas'uliga murojaat yuboring."
    ),
    "faq_jadval": (
        "📅 <b>Dars jadvali va auditoriyalar:</b>\n"
        "Joriy dars jadvali HEMIS talaba kabinetida va kafedra e'lonlar taxtasida ko'rsatilgan. "
        "Agar xatolik yoki to'qnashuv (overlap) bo'lsa, murojaat yuboring."
    ),
    "faq_bmi": (
        "🎓 <b>Kurs ishi, amaliyot va BMI:</b>\n"
        "Amaliyot yo'llanmasi va BMI mavzularini tasdiqlash kafedra mas'ul o'qituvchilari tomonidan amalga oshiriladi. "
        "Shablonlar va metodik qo'llanmalarni kafedra kabinetidan olishingiz mumkin."
    ),
    "faq_imtihon": (
        "📝 <b>Imtihon va apellyatsiya:</b>\n"
        "Imtihon bahosidan norozi bo'lsangiz, natija e'lon qilingandan so'ng 24-48 soat ichida apellyatsiya "
        "arizasini topshirishingiz kerak. Shu bot orqali shoshilinch murojaat yuboring."
    ),
}


# ==============================================================================
# MATN TEKSHIRISH (NOTO'G'RI XABARLARGA HIMOYA)
# ==============================================================================
def validate_text(text: str):
    if not text:
        return False, "⚠️ Iltimos, murojaatingizni matn ko'rinishida yozib yuboring."

    cleaned = text.strip()
    if len(cleaned) < 8:
        return False, (
            "⚠️ Murojaat matni juda qisqa (kamida 8 ta belgi bo'lishi kerak).\n"
            "Iltimos, muammoingizni batafsilroq yozing."
        )

    if len(cleaned) > 1500:
        return False, "⚠️ Murojaat matni juda uzun (maksimum 1500 ta belgi). Iltimos, qisqaroq bayon qiling."

    # Faqat raqam, tinish belgilari yoki emojilardan iborat bo'lsa
    if not re.search(r"[a-zA-Zа-яА-ЯёЁўқғҳЎҚҒҲ]", cleaned):
        return False, "⚠️ Iltimos, faqat raqam yoki belgi emas, tushunarli matn yozing."

    # Bir xil harfning takrorlanishi (masalan: "aaaaaaa")
    if len(set(cleaned.lower().replace(" ", ""))) <= 2:
        return False, "⚠️ Tushunarsiz matn aniqlandi. Iltimos, haqiqiy murojaatingizni yozing."

    return True, cleaned


# ==============================================================================
# BUYRUQLAR VA MENYU HANDLERLARI
# ==============================================================================
@bot.message_handler(commands=["start"])
def send_welcome(message):
    user_name = message.from_user.first_name or "Talaba"
    bot.send_message(
        message.chat.id,
        f"Assalomu alaykum, <b>{user_name}</b>! 👋\n"
        f"«Kafedra Smart-Murojaat» tizimiga xush kelibsiz.\n\n"
        f"🤖 Menga murojaatingizni <b>o'zbek, rus yoki ingliz</b> tillarida yozib yuboring. "
        f"Sun'iy intellekt uni avtomatik tahlil qilib, kerakli bo'lim va mas'ulga yo'naltiradi.\n\n"
        f"Pastdagi tugmalardan foydalanishingiz mumkin:",
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@bot.message_handler(commands=["help"])
@bot.message_handler(func=lambda m: m.text == "ℹ️ Yordam")
def send_help(message):
    bot.send_message(
        message.chat.id,
        "ℹ️ <b>Botdan foydalanish qo'llanmasi:</b>\n\n"
        "1️⃣ <b>Murojaat yuborish:</b> Shunchaki savol, shikoyat yoki taklifingizni matn ko'rinishida yozing.\n"
        "2️⃣ <b>/holat:</b> Yuborgan murojaatlaringiz holatini va mas'ul shaxsni tekshiring.\n"
        "3️⃣ <b>/faq:</b> Ko'p beriladigan savollarga tezkor javob oling.\n"
        "4️⃣ <b>/ichki:</b> Kafedra ichki ishlari va muhim muddatlar jadvalini ko'ring.\n\n"
        "🔔 <i>Murojaatingiz holati o'zgarganda sizga avtomatik xabar keladi!</i>",
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text == "📝 Murojaat yuborish")
def prompt_inquiry(message):
    bot.send_message(
        message.chat.id,
        "✍️ Murojaatingizni batafsil yozib yuboring (o'zbek, rus yoki ingliz tilida).\n"
        "<i>Masalan: «Ertaga 2-parada dars qaysi auditoriyada bo'ladi?»</i>",
        parse_mode="HTML",
    )


@bot.message_handler(commands=["faq"])
@bot.message_handler(func=lambda m: m.text == "❓ FAQ (Savol-javob)")
def send_faq(message):
    bot.send_message(
        message.chat.id,
        "❓ <b>Tez-tez so'raladigan savollar:</b>\nKerakli mavzuni tanlang:",
        parse_mode="HTML",
        reply_markup=faq_inline_keyboard(),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("faq_"))
def handle_faq_callback(call):
    answer = FAQ_ANSWERS.get(call.data, "Ma'lumot topilmadi.")
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, answer, parse_mode="HTML")


@bot.message_handler(commands=["holat"])
@bot.message_handler(func=lambda m: m.text == "🔍 Murojaat holati")
def check_status(message):
    chat_id = message.chat.id
    wait_msg = bot.send_message(chat_id, "🔍 Murojaatlaringiz holati tekshirilmoqda...")
    try:
        resp = requests.get(
            APPS_SCRIPT_URL,
            params={"action": "status", "chat_id": str(chat_id)},
            timeout=10,
        )
        data = resp.json()
        if not data or (isinstance(data, dict) and data.get("error")):
            bot.edit_message_text(
                "📭 Sizning nomingizdan hozircha murojaatlar topilmadi.",
                chat_id,
                wait_msg.message_id,
            )
            return

        lines = ["📋 <b>Sizning murojaatlaringiz holati:</b>\n"]
        # Oxirgi 5 ta murojaatni ko'rsatamiz
        for item in data[-5:][::-1]:
            req_id = item.get("ID", "—")
            matn = str(item.get("Murojaat matni", ""))[:55]
            bolim = item.get("Bo'lim", "—")
            masul = item.get("Mas'ul", "Kafedra")
            muddat = item.get("Muddat", "—")
            holat = item.get("Holat", "Yangi 🆕")
            izoh = item.get("Izoh", "")
            lines.append(
                f"🆔 <b>{req_id}</b> | <b>{holat}</b>\n"
                f"📝 <i>{matn}...</i>\n"
                f"📂 Bo'lim: {bolim}\n"
                f"👤 Mas'ul: {masul} | ⏳ Muddat: {muddat}"
                + (f"\n💬 Izoh: {izoh}" if izoh else "")
                + "\n"
            )

        bot.edit_message_text(
            "\n".join(lines),
            chat_id,
            wait_msg.message_id,
            parse_mode="HTML",
        )
    except Exception as e:
        print("Holat tekshirishda xatolik:", e)
        bot.edit_message_text(
            "⚠️ Baza bilan bog'lanishda xatolik yuz berdi. Birozdan so'ng qayta urinib ko'ring.",
            chat_id,
            wait_msg.message_id,
        )


@bot.message_handler(commands=["ichki"])
@bot.message_handler(func=lambda m: m.text == "🏢 Kafedra ichki ishlari")
def department_internal(message):
    chat_id = message.chat.id
    default_items = [
        {"Sarlavha": "Kafedra yig'ilishi", "Mas'ul": "Kafedra mudiri", "Muddat": "Har juma, 14:00", "Holat": "Rejada"},
        {"Sarlavha": "BMI mavzularini tasdiqlash", "Mas'ul": "Ilmiy rahbarlar", "Muddat": "Oyning 20-sanasigacha", "Holat": "Jarayonda"},
        {"Sarlavha": "Oraliq nazorat ballarini kiritish", "Mas'ul": "Fan o'qituvchilari", "Muddat": "Hafta oxirigacha", "Holat": "Muhim"},
        {"Sarlavha": "Talabalar qabul vaqti", "Mas'ul": "Kafedra metodisti", "Muddat": "Dush–Juma, 09:00–17:00", "Holat": "Faol"},
    ]
    try:
        resp = requests.get(APPS_SCRIPT_URL, params={"action": "ichki"}, timeout=6)
        items = resp.json() if resp.status_code == 200 else default_items
        if not isinstance(items, list) or len(items) == 0:
            items = default_items
    except Exception:
        items = default_items

    lines = ["🏢 <b>Kafedra ichki ishlari va qabul jadvali:</b>\n"]
    for idx, it in enumerate(items, 1):
        sarlavha = it.get("Sarlavha", "")
        masul_val = it.get("Mas'ul", "—")
        muddat_val = it.get("Muddat", "—")
        holat_val = it.get("Holat", "—")
        lines.append(
            f"{idx}. <b>{sarlavha}</b>\n"
            f"   👤 Mas'ul: {masul_val} | ⏳ {muddat_val} | 📌 {holat_val}"
        )
    bot.send_message(chat_id, "\n".join(lines), parse_mode="HTML")


# ==============================================================================
# NOTO'G'RI TURDAGI XABARLARGA HIMOYA (STIKER, RASM, OVOZ, FAYL...)
# ==============================================================================
@bot.message_handler(content_types=["photo", "video", "audio", "voice", "document", "sticker", "location", "contact"])
def handle_non_text(message):
    bot.reply_to(
        message,
        "⚠️ Kechirasiz, sun'iy intellekt faqat <b>matnli</b> murojaatlarni tahlil qiladi.\n"
        "Iltimos, murojaatingizni so'z bilan yozib yuboring.",
        parse_mode="HTML",
    )


# ==============================================================================
# ASOSIY MUROJAATNI QABUL QILISH VA AI TAHLIL
# ==============================================================================
@bot.message_handler(func=lambda message: True, content_types=["text"])
def handle_message(message):
    chat_id = message.chat.id
    user_text = message.text or ""

    # Buyruq bilan boshlanadigan noma'lum komandalar
    if user_text.startswith("/"):
        bot.reply_to(
            message,
            "❓ Noma'lum buyruq. Mavjud buyruqlar: /start, /holat, /faq, /ichki, /help",
        )
        return

    # Anti-spam tekshiruvi
    now = time.time()
    last_time = LAST_REQUEST_TIME.get(chat_id, 0)
    if now - last_time < COOLDOWN_SECONDS:
        bot.reply_to(
            message,
            f"⏳ Iltimos, ketma-ket xabar yubormang. {int(COOLDOWN_SECONDS - (now - last_time)) + 1} soniyadan so'ng urinib ko'ring.",
        )
        return

    # Matn validatsiyasi
    is_valid, result_or_err = validate_text(user_text)
    if not is_valid:
        bot.reply_to(message, result_or_err)
        return

    if not all([vectorizer, model_bolim, model_hissiyot, model_muhimlik]):
        bot.reply_to(message, "❌ AI modellari yuklanmagan. Iltimos, avval `train_model.py` ni ishga tushiring.")
        return

    LAST_REQUEST_TIME[chat_id] = now
    user_name = message.from_user.first_name or "Noma'lum"
    username = f"@{message.from_user.username}" if message.from_user.username else "Yo'q"

    try:
        # 1. AI orqali 3 ta ko'rsatkichni bashorat qilish
        X_vec = vectorizer.transform([result_or_err])
        bolim = model_bolim.predict(X_vec)[0]
        hissiyot = model_hissiyot.predict(X_vec)[0]
        muhimlik = model_muhimlik.predict(X_vec)[0]

        # Ishonchlilik darajasi (agar model predict_proba qo'llab-quvvatlasa)
        conf_text = ""
        if hasattr(model_bolim, "predict_proba"):
            conf = max(model_bolim.predict_proba(X_vec)[0]) * 100
            conf_text = f" ({conf:.0f}% ishonch)"

        # 2. Google Sheets bazasiga yuborish
        req_id = "—"
        masul = "Kafedra mas'uli"
        muddat = "3 ish kuni"
        db_saved = False

        try:
            response = requests.post(
                APPS_SCRIPT_URL,
                json={
                    "action": "create",
                    "chat_id": str(chat_id),
                    "foydalanuvchi": user_name,
                    "username": username,
                    "text": result_or_err,
                    "bolim": bolim,
                    "hissiyot": hissiyot,
                    "muhimlik": muhimlik,
                },
                timeout=10,
            )
            if response.status_code == 200:
                res_json = response.json()
                req_id = res_json.get("id", "—")
                masul = res_json.get("masul", masul)
                muddat = res_json.get("muddat", muddat)
                db_saved = True
        except Exception as net_err:
            print("Google Sheets bilan bog'lanishda xatolik:", net_err)

        # 3. Talabaga natijani qaytarish
        status_note = (
            f"🆔 <b>Murojaat ID:</b> <code>{req_id}</code>\n"
            f"👤 <b>Mas'ul:</b> {masul}\n"
            f"⏳ <b>Ko'rib chiqish muddati:</b> {muddat}\n\n"
            f"🔔 <i>Holat o'zgarganda sizga avtomatik xabar keladi. Tekshirish uchun: /holat</i>"
            if db_saved
            else "⚠️ <i>Baza bilan aloqa vaqtincha uzildi, lekin tahlil saqlandi.</i>"
        )

        bot.reply_to(
            message,
            f"✅ <b>Murojaatingiz qabul qilindi va AI tahlilidan o'tdi!</b>\n\n"
            f"📂 <b>Yo'nalish:</b> {bolim}{conf_text}\n"
            f"💬 <b>Hissiyot:</b> {hissiyot}\n"
            f"⚡ <b>Muhimlik:</b> {muhimlik}\n\n"
            f"{status_note}",
            parse_mode="HTML",
            reply_markup=main_menu(),
        )
    except Exception as err:
        print("Xatolik yuz berdi:", err)
        bot.reply_to(message, "❌ Tizimda xatolik yuz berdi, iltimos keyinroq urinib ko'ring.")


if __name__ == "__main__":
    print("🤖 Kafedra Smart-Murojaat boti ishga tushdi...")
    bot.infinity_polling(timeout=30, long_polling_timeout=30)
