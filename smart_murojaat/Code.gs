// ==============================================================================
// KAFEDRA SMART-MUROJAAT — GOOGLE APPS SCRIPT (BAZA, JSON API VA AVTOMATIKA)
// ==============================================================================

const BOT_TOKEN = "9278583430:AAHJnqKbBd8XKkn1wg-sRzl8ocdR154wsJ4";
const SHEET_NAME = "Murojaatlar";
const INTERNAL_SHEET_NAME = "Ichki_ishlar";

const HEADERS = [
  "ID", "Sana", "Chat ID", "Foydalanuvchi", "Username",
  "Murojaat matni", "Bo'lim", "Hissiyot", "Muhimlik",
  "Mas'ul", "Muddat", "Holat", "Izoh"
];

// Bo'limga qarab avtomatik mas'ul biriktirish
function getMasulByBolim(bolim) {
  const map = {
    "O'quv jarayoni va jadval": "O'quv ishlari bo'yicha mas'ul",
    "Imtihon va baholash": "Kafedra mudiri / Nazorat komissiyasi",
    "Ma'lumotnoma va hujjatlar": "Kafedra metodisti / Dekanat",
    "Amaliyot, kurs ishi va BMI": "Amaliyot va BMI koordinatori",
    "Shikoyat va takliflar": "Kafedra mudiri"
  };
  return map[bolim] || "Kafedra mas'uli";
}

// Muhimlikka qarab avtomatik muddat belgilash
function getDeadlineByMuhimlik(muhimlik) {
  const d = new Date();
  let days = 3;
  if (String(muhimlik).indexOf("Yuqori") !== -1) days = 1;
  else if (String(muhimlik).indexOf("Past") !== -1) days = 5;
  d.setDate(d.getDate() + days);
  return Utilities.formatDate(d, Session.getScriptTimeZone(), "yyyy-MM-dd");
}

// Jadvalni olish yoki yaratish
function getOrCreateSheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    sheet = ss.insertSheet(SHEET_NAME);
  }
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADERS);
    sheet.getRange(1, 1, 1, HEADERS.length)
      .setFontWeight("bold")
      .setBackground("#0d6efd")
      .setFontColor("#ffffff");
    sheet.setFrozenRows(1);
  }
  return sheet;
}

// Telegramga xabar yuborish
function sendTelegramNotification(chatId, text) {
  if (!chatId || !BOT_TOKEN) return;
  const url = "https://api.telegram.org/bot" + BOT_TOKEN + "/sendMessage";
  const payload = {
    chat_id: String(chatId),
    text: text,
    parse_mode: "HTML"
  };
  try {
    UrlFetchApp.fetch(url, {
      method: "post",
      contentType: "application/json",
      payload: JSON.stringify(payload),
      muteHttpExceptions: true
    });
  } catch (err) {
    Logger.log("Telegram xabar yuborishda xatolik: " + err);
  }
}

// 1. POST SO'ROVLARI (Botdan yangi murojaat yoki Web-paneldan holat yangilash)
function doPost(e) {
  try {
    const data = JSON.parse(e.postData.contents);
    const sheet = getOrCreateSheet();

    // A) Web-panel orqali holatni yangilash
    if (data.action === "update_status") {
      const rows = sheet.getDataRange().getValues();
      const targetId = String(data.id || "").trim();
      for (let i = 1; i < rows.length; i++) {
        if (String(rows[i][0]).trim() === targetId) {
          const rowNum = i + 1;
          if (data.masul !== undefined) sheet.getRange(rowNum, 10).setValue(data.masul);
          if (data.muddat !== undefined) sheet.getRange(rowNum, 11).setValue(data.muddat);
          if (data.holat !== undefined) sheet.getRange(rowNum, 12).setValue(data.holat);
          if (data.izoh !== undefined) sheet.getRange(rowNum, 13).setValue(data.izoh);

          const chatId = rows[i][2];
          const matn = String(rows[i][5] || "").substring(0, 60);
          const msg =
            "🔔 <b>Murojaatingiz holati yangilandi!</b>\n\n" +
            "🆔 <b>ID:</b> <code>" + targetId + "</code>\n" +
            "📝 <b>Matn:</b> <i>" + matn + "...</i>\n" +
            "📌 <b>Yangi holat:</b> " + (data.holat || rows[i][11]) + "\n" +
            "👤 <b>Mas'ul:</b> " + (data.masul || rows[i][9]) + "\n" +
            (data.izoh ? "💬 <b>Izoh:</b> " + data.izoh : "");
          sendTelegramNotification(chatId, msg);

          return ContentService.createTextOutput(JSON.stringify({ status: "updated", id: targetId }))
            .setMimeType(ContentService.MimeType.JSON);
        }
      }
      return ContentService.createTextOutput(JSON.stringify({ status: "not_found" }))
        .setMimeType(ContentService.MimeType.JSON);
    }

    // B) Telegram botdan yangi murojaat qo'shish
    const lastRow = sheet.getLastRow();
    const newId = "MR-" + (1000 + lastRow);
    const sana = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), "yyyy-MM-dd HH:mm");
    const masul = getMasulByBolim(data.bolim);
    const muddat = getDeadlineByMuhimlik(data.muhimlik);
    const holat = "Yangi 🆕";

    sheet.appendRow([
      newId,
      sana,
      String(data.chat_id || ""),
      data.foydalanuvchi || "Noma'lum",
      data.username || "Yo'q",
      data.text || "",
      data.bolim || "",
      data.hissiyot || "",
      data.muhimlik || "",
      masul,
      muddat,
      holat,
      ""
    ]);

    return ContentService.createTextOutput(JSON.stringify({
      status: "ok",
      id: newId,
      masul: masul,
      muddat: muddat
    })).setMimeType(ContentService.MimeType.JSON);

  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({ status: "error", message: err.toString() }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

// 2. GET SO'ROVLARI (Web Admin Panel JSON API, /holat va /ichki)
function doGet(e) {
  try {
    const action = (e && e.parameter && e.parameter.action) ? e.parameter.action : "list";

    // Kafedra ichki ishlari
    if (action === "ichki") {
      const ss = SpreadsheetApp.getActiveSpreadsheet();
      const internalSheet = ss.getSheetByName(INTERNAL_SHEET_NAME);
      if (internalSheet && internalSheet.getLastRow() > 1) {
        const vals = internalSheet.getDataRange().getValues();
        const hdrs = vals[0];
        const res = [];
        for (let i = 1; i < vals.length; i++) {
          const obj = {};
          hdrs.forEach((h, idx) => obj[h] = vals[i][idx]);
          res.push(obj);
        }
        return ContentService.createTextOutput(JSON.stringify(res))
          .setMimeType(ContentService.MimeType.JSON);
      }
      const fallback = [
        { "Sarlavha": "Kafedra yig'ilishi", "Mas'ul": "Kafedra mudiri", "Muddat": "Har juma, 14:00", "Holat": "Rejada" },
        { "Sarlavha": "BMI mavzularini tasdiqlash", "Mas'ul": "Ilmiy rahbarlar", "Muddat": "Oyning 20-sanasigacha", "Holat": "Jarayonda" },
        { "Sarlavha": "Oraliq nazorat ballarini kiritish", "Mas'ul": "Fan o'qituvchilari", "Muddat": "Hafta oxirigacha", "Holat": "Muhim" }
      ];
      return ContentService.createTextOutput(JSON.stringify(fallback))
        .setMimeType(ContentService.MimeType.JSON);
    }

    const sheet = getOrCreateSheet();
    const values = sheet.getDataRange().getValues();
    if (values.length <= 1) {
      return ContentService.createTextOutput(JSON.stringify([]))
        .setMimeType(ContentService.MimeType.JSON);
    }

    const headers = values[0];
    const chatIdFilter = (e && e.parameter && e.parameter.chat_id) ? String(e.parameter.chat_id) : null;
    const result = [];

    for (let i = 1; i < values.length; i++) {
      const rowObj = {};
      headers.forEach((h, idx) => {
        rowObj[h] = values[i][idx];
      });
      if (action === "status" && chatIdFilter) {
        if (String(rowObj["Chat ID"]) === chatIdFilter) {
          result.push(rowObj);
        }
      } else {
        result.push(rowObj);
      }
    }

    return ContentService.createTextOutput(JSON.stringify(result))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({ error: err.toString() }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

// 3. AVTOMATIK BILDIRISHNOMA (Google Sheets ichida Holat o'zgartirilganda ishlaydi)
// DIQQAT: Triggers -> Add Trigger -> onEditTrigger -> From spreadsheet -> On edit qilib ulang!
function onEditTrigger(e) {
  if (!e || !e.range) return;
  const sheet = e.range.getSheet();
  if (sheet.getName() !== SHEET_NAME) return;

  const row = e.range.getRow();
  const col = e.range.getColumn();
  // 12-ustun = Holat, 13-ustun = Izoh
  if (row <= 1 || (col !== 12 && col !== 13)) return;

  const rowData = sheet.getRange(row, 1, 1, HEADERS.length).getValues()[0];
  const reqId = rowData[0];
  const chatId = rowData[2];
  const matn = String(rowData[5] || "").substring(0, 60);
  const masul = rowData[9];
  const holat = rowData[11];
  const izoh = rowData[12];

  const msg =
    "🔔 <b>Murojaatingiz holati yangilandi!</b>\n\n" +
    "🆔 <b>ID:</b> <code>" + reqId + "</code>\n" +
    "📝 <b>Matn:</b> <i>" + matn + "...</i>\n" +
    "📌 <b>Yangi holat:</b> " + holat + "\n" +
    "👤 <b>Mas'ul:</b> " + masul + "\n" +
    (izoh ? "💬 <b>Izoh:</b> " + izoh : "");

  sendTelegramNotification(chatId, msg);
}
