import json
import os
from datetime import datetime
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters
import dateparser

# Verileri kaydedeceğimiz dosya adı
DATA_FILE = "events.json"

# --- Türkçe Karakter Uyumlu Küçük Harfe Çevirme ---
def tr_lower(text):
    # Önce sorunlu Türkçe karakterleri manuel değiştiriyoruz
    text = text.replace("I", "ı").replace("İ", "i")
    # Geri kalanları standart python fonksiyonu ile küçültüyoruz
    return text.lower()

# --- Veri Kayıt İşlemleri ---
def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# --- Bot Komutları ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Merhaba! Ben geri sayım botuyum.\n\n"
        "Bana bir olay ismi yaz, tarihini kaydedeyim.\n"
        "Sonra tekrar ismini yazdığında ne kadar kaldığını söylerim."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    
    raw_text = update.message.text
    # Özel Türkçe fonksiyonunu kullanarak küçültüyoruz
    text = tr_lower(raw_text).strip()
    
    data = load_data()

    if user_id not in data:
        data[user_id] = {}

    # DURUM 1: Bot tarih bekliyor mu?
    if context.user_data.get('waiting_for_date'):
        event_name = context.user_data['event_name'] # Bu zaten tr_lower yapılmış hali
        
        # Tarihi işle
        parsed_date = dateparser.parse(raw_text, languages=['tr'])

        if parsed_date:
            data[user_id][event_name] = parsed_date.isoformat()
            save_data(data)
            
            del context.user_data['waiting_for_date']
            del context.user_data['event_name']
            
            # Olay ismini orijinal haliyle değil, kullanıcı ne anlıyorsa öyle yazdırıyoruz ama kayıt "küçük" yapıldı.
            await update.message.reply_text(f"✅ Kaydedildi: {parsed_date.strftime('%d %B %Y')}")
        else:
            await update.message.reply_text("❌ Tarihi anlayamadım. Lütfen geçerli bir tarih gir.")
        return

    # DURUM 2: Girilen metin kayıtlı mı?
    if text in data[user_id]:
        target_date = datetime.fromisoformat(data[user_id][text])
        now = datetime.now()
        remaining = target_date - now
        
        # Kalan süreyi hesaplama
        days = remaining.days
        seconds = remaining.seconds
        hours = seconds // 3600
        
        if days < 0:
             await update.message.reply_text(f"Bu tarih geçeli {abs(days)} gün oldu.")
        else:
            await update.message.reply_text(f"⏳ Kalan süre:\n👉 {days} gün, {hours} saat.")
        return

    # DURUM 3: Yeni kayıt başlat
    context.user_data['waiting_for_date'] = True
    context.user_data['event_name'] = text # İsmi "burak izin" (veya tr karakterli haliyle) kaydediyoruz
    
    await update.message.reply_text(f"📝 '{raw_text}' için bir tarih girin:")

# --- Ana Çalıştırma Bloğu ---
if __name__ == '__main__':
    TOKEN = "TOKEN_BURAYA_YAZMA" 
    
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))

    print("Bot çalışıyor...")
    app.run_polling()