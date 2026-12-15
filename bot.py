import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters,
)

ADMIN_ID = int(os.environ["ADMIN_ID"])
PAY_NUMBER = "0779096359"
PAY_NAME = "Joseph Simbili"

# poster: weka "photo:..." uliyopewa na bot (au iache tupu "")
# files: weka "video:..." au "document:..." (series ina nyingi)
CATALOG = {
    "1": {"title": "BOSS MCHAWI SEASON 2", "price": 500,
          "info": "Series - Episodes 10", "poster": "", "files": []},
    "2": {"title": "DUNIA SEASON 2", "price": 500,
          "info": "Series - Episodes 10", "poster": "", "files": []},
}

HELP_TEXT = (
    "ℹ️ Jinsi ya kununua:\n\n"
    "1. Andika /movies na uchague filamu\n"
    "2. Bonyeza Nunua Sasa\n"
    f"3. Lipa kwa Tigo Pesa kwenda {PAY_NUMBER} ({PAY_NAME})\n"
    "4. Tuma hapa screenshot ya ujumbe wa muamala\n"
    "5. Ukithibitishwa, unapokea filamu yako hapa hapa ✅"
)


def list_keyboard():
    rows = [
        [InlineKeyboardButton(f"🎬 {m['title']} - TSh {m['price']}", callback_data=f"view:{k}")]
        for k, m in CATALOG.items()
    ]
    return InlineKeyboardMarkup(rows)


def menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 Orodha ya Filamu", callback_data="list")],
        [InlineKeyboardButton("ℹ️ Jinsi ya Kununua", callback_data="help")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Karibu BABA JOY MOVIES! 🎬\n"
        "Filamu na series kwa bei nafuu, TSh 500 tu.\n\n"
        "Chagua hapa chini:",
        reply_markup=menu_keyboard(),
    )


async def movies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎬 Chagua filamu:", reply_markup=list_keyboard())


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT)


async def search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args).lower().strip()
    if not query:
        await update.message.reply_text("Andika jina baada ya /search, mfano: /search boss")
        return
    rows = [
        [InlineKeyboardButton(f"🎬 {m['title']} - TSh {m['price']}", callback_data=f"view:{k}")]
        for k, m in CATALOG.items() if query in m["title"].lower()
    ]
    if not rows:
        await update.message.reply_text("Hakuna filamu iliyopatikana. Andika /movies kuona zote.")
        return
    await update.message.reply_text("🔍 Matokeo:", reply_markup=InlineKeyboardMarkup(rows))


async def menu_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "list":
        await q.message.reply_text("🎬 Chagua filamu:", reply_markup=list_keyboard())
    else:
        await q.message.reply_text(HELP_TEXT)


async def view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    item_id = q.data.split(":")[1]
    item = CATALOG[item_id]
    caption = (
        f"🎬 {item['title']}\n"
        f"📺 {item['info']}\n"
        f"💰 Bei: TSh {item['price']}\n\n"
        f"⚡ Unapokea moja kwa moja baada ya malipo kuthibitishwa."
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Nunua Sasa", callback_data=f"buy:{item_id}")],
        [InlineKeyboardButton("◀️ Rudi", callback_data="list")],
    ])
    if item["poster"]:
        poster_id = item["poster"].split(":", 1)[1]
        await q.message.reply_photo(poster_id, caption=caption, reply_markup=kb)
    else:
        await q.message.reply_text(caption, reply_markup=kb)


async def buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    item_id = q.data.split(":")[1]
    item = CATALOG[item_id]
    context.user_data["item"] = item_id
    await q.message.reply_text(
        f"🎬 {item['title']}\n"
        f"Bei: TSh {item['price']}\n\n"
        f"Lipa kwa Tigo Pesa:\n"
        f"Namba: {PAY_NUMBER}\n"
        f"Jina: {PAY_NAME}\n\n"
        f"Baada ya kulipa, tuma hapa picha (screenshot) ya ujumbe wa muamala."
    )


async def proof(update: Update, context: ContextTypes.DEFAULT_TYPE):
    item_id = context.user_data.get("item")
    if not item_id:
        await update.message.reply_text("Andika /movies kuchagua filamu kwanza.")
        return
    user = update.effective_user
    item = CATALOG[item_id]
    await update.message.forward(chat_id=ADMIN_ID)
    buttons = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Thibitisha", callback_data=f"ok:{user.id}:{item_id}"),
        InlineKeyboardButton("❌ Kataa", callback_data=f"no:{user.id}:{item_id}"),
    ]])
    await context.bot.send_message(
        ADMIN_ID,
        f"Ombi jipya\nFilamu: {item['title']}\nBei: TSh {item['price']}\n"
        f"Mteja: {user.full_name}\nID: {user.id}",
        reply_markup=buttons,
    )
    await update.message.reply_text(
        "Asante! Tunahakiki malipo yako. Utapokea filamu hivi punde. ⏳"
    )


async def decide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.from_user.id != ADMIN_ID:
        return
    action, uid, item_id = q.data.split(":")
    uid = int(uid)
    item = CATALOG[item_id]
    if action == "no":
        await context.bot.send_message(
            uid, "❌ Malipo hayajathibitishwa. Hakikisha umelipa, kisha utume uthibitisho sahihi."
        )
        await q.edit_message_text("❌ Umekataa ombi hili.")
        return
    if not item["files"]:
        await q.edit_message_text("⚠️ Hakuna faili kwenye filamu hii bado. Iweke kwenye CATALOG.")
        return
    await context.bot.send_message(uid, f"✅ Malipo yamethibitishwa! Hii hapa: {item['title']}")
    for f in item["files"]:
        kind, fid = f.split(":", 1)
        if kind == "video":
            await context.bot.send_video(uid, fid)
        else:
            await context.bot.send_document(uid, fid)
    await context.bot.send_message(uid, "Asante kwa kununua BABA JOY MOVIES 🙏🎬")
    await q.edit_message_text(f"✅ Imetumwa: {item['title']}")


async def getid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    m = update.message
    if m.video:
        await m.reply_text(f"video:{m.video.file_id}")
    elif m.photo:
        await m.reply_text(f"photo:{m.photo[-1].file_id}")
    else:
        await m.reply_text(f"document:{m.document.file_id}")


app = Application.builder().token(os.environ["BOT_TOKEN"]).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("movies", movies))
app.add_handler(CommandHandler("help", help_cmd))
app.add_handler(CommandHandler("search", search))
app.add_handler(CallbackQueryHandler(menu_buttons, pattern="^(list|help)$"))
app.add_handler(CallbackQueryHandler(view, pattern="^view:"))
app.add_handler(CallbackQueryHandler(buy, pattern="^buy:"))
app.add_handler(CallbackQueryHandler(decide, pattern="^(ok|no):"))
app.add_handler(MessageHandler(
    filters.User(ADMIN_ID) & (filters.VIDEO | filters.PHOTO | filters.Document.ALL), getid
))
app.add_handler(MessageHandler(
    filters.PHOTO | (filters.TEXT & ~filters.COMMAND), proof
))
app.run_polling()
