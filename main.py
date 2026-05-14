import telebot
from telebot import types
from flask import Flask
from threading import Thread
import time
from datetime import datetime
import os

# --- الإعدادات الأساسية ---
TOKEN = '8774143267:AAGmMjBXTEGWzealLPQsB3TzrH5wL558E2w'
ADMIN_ID = 5501948937
ADMIN_USERNAME = "@Sheikh1508"
CHANNEL_USERNAME = "@EmpireArab"

bot = telebot.TeleBot(TOKEN)
app = Flask('')

# --- كود منع التوقف (Flask Server) ---
@app.route('/')
def home():
    return "Empire Bot is Running 24/7! 🚀"

def run():
    # استخدام منفذ الاستضافة أو 8080 كافتراضي
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()

# --- قاعدة البيانات المؤقتة ---
users_data = {}
pending_promotes = {}

def check_user(uid):
    if uid not in users_data:
        users_data[uid] = {
            'points': 100, 
            'history': ["🆕 تسجيل في البوت"],
            'total_promotes': 0,
            'status': 'active'
        }
    return users_data[uid]

# --- 1. القائمة الرئيسية ---
@bot.message_handler(commands=['start'])
def start(message):
    uid = message.from_user.id
    check_user(uid)
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add('➕ جمع نقاط', '🚀 نشر قناتي', '📜 سجل نشاطاتي', '👤 حسابي', '💳 شراء نقاط', '👨‍💻 المالك')
    if uid == ADMIN_ID:
        markup.add('⚙️ لوحة الإدارة')
    
    welcome_text = f"✨ **أهلاً بك في نظام الإمبراطورية** ✨\n\nإدارة: {ADMIN_USERNAME}\nاستخدم القائمة بالأسفل لإدارة نشاطك."
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup, parse_mode="Markdown")

# --- 2. سجل نشاطاتي ---
@bot.message_handler(func=lambda m: m.text == '📜 سجل نشاطاتي')
def show_history(message):
    uid = message.from_user.id
    check_user(uid)
    history_list = users_data[uid]['history'][-10:]
    history_text = "📜 **سجل نشاطاتك الأخير:**\n\n"
    for act in history_list:
        history_text += f"{act}\n"
    history_text += f"\n📊 **إجمالي القنوات المنشورة:** `{users_data[uid]['total_promotes']}`"
    bot.send_message(message.chat.id, history_text, parse_mode="Markdown")

# --- 3. نشر القنوات (تلقائي 10 ثواني) ---
@bot.message_handler(func=lambda m: m.text == '🚀 نشر قناتي')
def pub_img(message):
    uid = message.from_user.id
    if check_user(uid)['points'] < 50:
        return bot.send_message(message.chat.id, "❌ نقاطك لا تكفي (تحتاج 50 نقطة).")
    msg = bot.send_message(message.chat.id, "📸 أرسل صورة إعلانك مع الوصف الآن:")
    bot.register_next_step_handler(msg, review_pub)

def review_pub(message):
    if message.content_type != 'photo':
        return bot.send_message(message.chat.id, "❌ يرجى إرسال صورة مع وصف.")
    
    uid = message.from_user.id
    pid = message.photo[-1].file_id
    cap = message.caption or "قناة مميزة"
    rid = f"p_{uid}_{int(time.time())}"
    
    pending_promotes[rid] = {'p': pid, 'c': cap, 's': 'ok'}
    
    m = types.InlineKeyboardMarkup()
    m.add(types.InlineKeyboardButton("🚫 إيقاف النشر فوراً", callback_data=f"stop_{rid}"))
    bot.send_photo(ADMIN_ID, pid, caption=f"📣 طلب نشر جديد من {uid}:\n{cap}", reply_markup=m)
    bot.send_message(message.chat.id, "⏳ جاري المعالجة.. سيتم النشر تلقائياً خلال 10 ثوانٍ.")
    
    Thread(target=wait_and_pub, args=(rid, uid)).start()

def wait_and_pub(rid, uid):
    time.sleep(10)
    if rid in pending_promotes and pending_promotes[rid]['s'] == 'ok':
        d = pending_promotes[rid]
        try:
            bot.send_photo(CHANNEL_USERNAME, d['p'], caption=f"{d['c']}\n\n✅ بواسطة: {CHANNEL_USERNAME}")
            users_data[uid]['points'] -= 50
            users_data[uid]['total_promotes'] += 1
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            users_data[uid]['history'].append(f"✅ نشر قناة - {now}")
            bot.send_message(uid, "🎉 مبروك! تم نشر قناتك بنجاح.")
        except Exception as e:
            bot.send_message(uid, f"❌ حدث خطأ أثناء النشر: {e}")
        finally:
            if rid in pending_promotes: del pending_promotes[rid]

# --- 4. لوحة الإدارة ---
@bot.message_handler(func=lambda m: m.text == '⚙️ لوحة الإدارة' and m.from_user.id == ADMIN_ID)
def admin_panel(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📋 كشف سجل عضو", callback_data="adm_check_history"))
    bot.send_message(ADMIN_ID, "🛠 **لوحة التحكم الشاملة:**", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def handle_calls(call):
    if call.data == "adm_check_history":
        msg = bot.send_message(ADMIN_ID, "أرسل ID العضو لمشاهدة سجله:")
        bot.register_next_step_handler(msg, view_member_history)
    
    elif call.data.startswith("stop_"):
        rid = call.data.replace("stop_", "")
        if rid in pending_promotes:
            pending_promotes[rid]['s'] = 'no'
            bot.edit_message_caption("🚫 تم إيقاف النشر بنجاح.", ADMIN_ID, call.message.message_id)

def view_member_history(message):
    try:
        target_id = int(message.text)
        if target_id in users_data:
            data = users_data[target_id]
            report = f"👤 سجل العضو: {target_id}\n💰 النقاط: {data['points']}\n📑 آخر العمليات:\n"
            for act in data['history'][-10:]:
                report += f"- {act}\n"
            bot.send_message(ADMIN_ID, report)
        else:
            bot.send_message(ADMIN_ID, "❌ العضو غير موجود.")
    except:
        bot.send_message(ADMIN_ID, "❌ أرسل أرقام فقط.")

# --- تشغيل البوت ---
if __name__ == "__main__":
    keep_alive()  # يبدأ تشغيل السيرفر لضمان الـ 24 ساعة
    print("Bot is Starting...")
    bot.infinity_polling(none_stop=True)
