import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

from db import dobavit_zapis, poluchit_zapisi, poluchit_vse_zapisi, ochistit_dannye_polzovatelya
from analyzer import nedelnyy_otchet, mesyachnyy_otchet, generirovat_insayty, postroit_grafik_nastroeniya

TOKEN = "8926418479:AAEfHAe9rjk3cCmrCrX1aenkYVEdU35rdn4"
bot = telebot.TeleBot(TOKEN)

sostoyaniya_polzovateley = {}
vremennye_dannye = {}

def glavnaya_klaviatura():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("➕ Zapiset den"), KeyboardButton("📊 Statistika"))
    kb.add(KeyboardButton("📜 Istoriya"), KeyboardButton("⚙️ Nastroiki"))
    return kb

def nastroenie_klaviatura():
    kb = InlineKeyboardMarkup(row_width=5)
    for i, emodzi in enumerate(["😞", "😐", "🙂", "😊", "🤩"], 1):
        kb.add(InlineKeyboardButton(f"{i} {emodzi}", callback_data=f"nastroenie_{i}"))
    return kb

def chasy_klaviatura(tip):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    knopki = ["0.5","1","2","4","Drugoe"] if tip == 'ucheba' else ["6","7","8","9","Drugoe"]
    for k in knopki:
        kb.add(KeyboardButton(k))
    kb.add(KeyboardButton("Otmena"))
    return kb

def ochistit_sostoyanie(chat_id):
    sostoyaniya_polzovateley.pop(chat_id, None)
    vremennye_dannye.pop(chat_id, None)

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id,
        "👋 Treker nastroeniya i produktivnosti.\nIspolzuy knopki.",
        reply_markup=glavnaya_klaviatura())

@bot.message_handler(commands=['add'])
def dobavit_komanda(message):
    sostoyaniya_polzovateley[message.chat.id] = 'ozhidanie_nastroeniya'
    bot.send_message(message.chat.id, "Oceni nastroenie (1-5):", reply_markup=nastroenie_klaviatura())

@bot.message_handler(commands=['stats'])
def statistika_komanda(message):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📅 Za nedelu", callback_data="stats_nedelya"))
    kb.add(InlineKeyboardButton("🗓 Za mesyac", callback_data="stats_mesyac"))
    kb.add(InlineKeyboardButton("🔍 Insayty", callback_data="stats_insayty"))
    kb.add(InlineKeyboardButton("📉 Grafik", callback_data="stats_grafik"))
    bot.send_message(message.chat.id, "Chto hochesh uznat?", reply_markup=kb)

@bot.message_handler(commands=['history'])
def istoriya_komanda(message):
    zapisi = poluchit_vse_zapisi(message.chat.id)
    if not zapisi:
        bot.send_message(message.chat.id, "Net zapisey.")
        return
    tekst = "📜 Istoriya:\n"
    for z in zapisi:
        tekst += f"{z['data']} | 😊{z['nastroenie']} | 📚{z['chasy_ucheby']}ch | 😴{z['chasy_sna']}ch"
        if z['kommentariy']: tekst += f" | {z['kommentariy']}"
        tekst += "\n"
    bot.send_message(message.chat.id, tekst[:4000])

@bot.message_handler(commands=['clear'])
def ochistit_komanda(message):
    ochistit_dannye_polzovatelya(message.chat.id)
    bot.send_message(message.chat.id, "✅ Dannye udaleny.", reply_markup=glavnaya_klaviatura())

@bot.callback_query_handler(func=lambda call: True)
def obrabotchik_callback(call):
    cid = call.message.chat.id
    if call.data.startswith("nastroenie_"):
        nastroenie = int(call.data.split("_")[1])
        vremennye_dannye[cid] = {'nastroenie': nastroenie}
        sostoyaniya_polzovateley[cid] = 'ozhidanie_ucheby'
        bot.edit_message_text(f"Nastroenie {nastroenie}/5. Teper chasy ucheby:", cid, call.message.message_id)
        bot.send_message(cid, "Vvedi chislo ili vyberi:", reply_markup=chasy_klaviatura('ucheba'))
    elif call.data == "stats_nedelya":
        zapisi = poluchit_zapisi(cid, 7)
        bot.send_message(cid, nedelnyy_otchet(zapisi))
    elif call.data == "stats_mesyac":
        zapisi = poluchit_zapisi(cid, 30)
        bot.send_message(cid, mesyachnyy_otchet(zapisi))
    elif call.data == "stats_insayty":
        zapisi = poluchit_zapisi(cid, 30)
        bot.send_message(cid, generirovat_insayty(zapisi))
    elif call.data == "stats_grafik":
        zapisi = poluchit_zapisi(cid, 30)
        buf = postroit_grafik_nastroeniya(zapisi)
        if buf:
            bot.send_photo(cid, buf, caption="Grafik nastroeniya")
        else:
            bot.send_message(cid, "Net dannyh")
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: True)
def obrabotchik_teksta(message):
    cid = message.chat.id
    sostoyanie = sostoyaniya_polzovateley.get(cid)
    tekst = message.text.strip()
    
    if sostoyanie == 'ozhidanie_ucheby':
        if tekst == "Otmena":
            ochistit_sostoyanie(cid)
            bot.send_message(cid, "Otmeneno", reply_markup=glavnaya_klaviatura())
            return
        if tekst == "Drugoe":
            bot.send_message(cid, "Vvedi chasy (chislo):")
            return
        try:
            val = float(tekst)
            if 0 <= val <= 24:
                vremennye_dannye[cid]['chasy_ucheby'] = val
                sostoyaniya_polzovateley[cid] = 'ozhidanie_sna'
                bot.send_message(cid, "Skolko spal?", reply_markup=chasy_klaviatura('son'))
            else:
                bot.send_message(cid, "0-24")
        except:
            bot.send_message(cid, "Nuzhno chislo")
    elif sostoyanie == 'ozhidanie_sna':
        if tekst == "Otmena":
            ochistit_sostoyanie(cid)
            bot.send_message(cid, "Otmeneno", reply_markup=glavnaya_klaviatura())
            return
        if tekst == "Drugoe":
            bot.send_message(cid, "Vvedi chasy sna:")
            return
        try:
            val = float(tekst)
            if 0 <= val <= 24:
                vremennye_dannye[cid]['chasy_sna'] = val
                sostoyaniya_polzovateley[cid] = 'ozhidanie_kommentariya'
                kb = ReplyKeyboardMarkup(resize_keyboard=True).add("Propustit")
                bot.send_message(cid, "Kommentariy ili Propustit:", reply_markup=kb)
            else:
                bot.send_message(cid, "0-24")
        except:
            bot.send_message(cid, "Nuzhno chislo")
    elif sostoyanie == 'ozhidanie_kommentariya':
        komment = "" if tekst == "Propustit" else tekst
        dannye = vremennye_dannye[cid]
        dobavit_zapis(cid, dannye['nastroenie'], dannye['chasy_ucheby'], dannye['chasy_sna'], komment)
        ochistit_sostoyanie(cid)
        bot.send_message(cid, "✅ Sokhraneno", reply_markup=glavnaya_klaviatura())
    else:
        if tekst == "➕ Zapiset den":
            dobavit_komanda(message)
        elif tekst == "📊 Statistika":
            statistika_komanda(message)
        elif tekst == "📜 Istoriya":
            istoriya_komanda(message)
        elif tekst == "⚙️ Nastroiki":
            bot.send_message(cid, "Nastroiki pozhe")
        else:
            bot.send_message(cid, "Ispolzuy knopki", reply_markup=glavnaya_klaviatura())

if __name__ == "__main__":
    from db import init_db
    init_db()
    print("Bot zapushchen")
    bot.infinity_polling()