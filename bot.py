import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters,
)

ADMIN_ID = int(os.environ["ADMIN_ID"])
PAY_NUMBER = "0779096359"
PAY_NAME = "Joseph Simbili"

CATALOG = {
    "1": {"title": "BOSS MCHAWI SEASON 2", "price": 500, "files": []},
    "2": {"title": "DUNIA SEASON 2", "price": 500, "files": []},
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Karibu BABA JOY MOVIES! 🎬\nAndika /movies kuona orodha ya filamu."
    )


async def movies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [
        [InlineKeyboardButton(f"{m['title']} - TSh {m['price']}", callback_data=f"buy:{k}")]
        for k, m in CATALOG.items()
    ]
    await update.message.reply_text("Chagua filamu:", reply_markup=InlineKeyboardMarkup(buttons))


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
        "Asante! Tunahakiki malipo yako. Utapokea filamu hivi punde."
    )


async def decide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if q.from_user.id != ADMIN_ID:
        await q.answer()
        return
    await q.answer()
    action, uid, item_id = q.data.split(":")
    uid = int(uid)
    item = CATALOG[item_id]
    if action == "no":
        await context.bot.send_message(
            uid, "Malipo hayajathibitishwa. Hakikisha umelipa, kisha utume uthibitisho sahihi."
        )
        await q.edit_message_text("❌ Umekataa ombi hili.")
        return
    if not item["files"]:
        await q.edit_message_text("⚠️ Hakuna faili kwenye filamu hii bado. Iweke kwenye CATALOG.")
        return
    for f in item["files"]:
        kind, fid = f.split(":", 1)
        if kind == "video":
            await context.bot.send_video(uid, fid)
        else:
            await context.bot.send_document(uid, fid)
    await q.edit_message_text(f"✅ Imetumwa: {item['title']}")


async def getid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    m = update.message
    if m.video:
        await m.reply_text(f"video:{m.video.file_id}")
    else:
        await m.reply_text(f"document:{m.document.file_id}")


app = Application.builder().token(os.environ["BOT_TOKEN"]).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("movies", movies))
app.add_handler(CallbackQueryHandler(buy, pattern="^buy:"))
app.add_handler(CallbackQueryHandler(decide, pattern="^(ok|no):"))
app.add_handler(MessageHandler(
    filters.User(ADMIN_ID) & (filters.VIDEO | filters.Document.ALL), getid
))
app.add_handler(MessageHandler(
    filters.PHOTO | (filters.TEXT & ~filters.COMMAND), proof
))
app.run_polling()
