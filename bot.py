import json
import logging
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
PAY_NUMBER = os.environ.get("PAY_NUMBER", "0779096359")
PAY_NAME = os.environ.get("PAY_NAME", "JOSEPH SIMBILI")
PRICE = 500
DATA_FILE = "data.json"

MOVIES = {
    "1": "HOPE 2026 - DJ MJUKUU",
    "2": "RESIDENT EVIL - BABU DJ",
    "3": "ROYAL SEAL - DJ MJUKUU",
    "4": "THEY WILL KILL YOU - BABU DJ",
    "5": "RANGO - BABU DJ",
    "6": "TERMINATOR DARK FATE - DJ MJUKUU",
}


def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"files": {}, "orders": {}, "pending": {}, "next": 1}


def save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Karibu BabaJoy Movies Store! 🎬\nTuma /movies kuona filamu zilizopo."
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"ID yako ni: {update.effective_user.id}")


async def movies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [
        [InlineKeyboardButton(f"{n}. {t} - TSh {PRICE}", callback_data=f"buy:{n}")]
        for n, t in MOVIES.items()
    ]
    await update.message.reply_text(
        "Chagua filamu unayotaka:", reply_markup=InlineKeyboardMarkup(buttons)
    )


async def on_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    movie_id = q.data.split(":")[1]
    data = load()
    data["pending"][str(q.from_user.id)] = movie_id
    save(data)
    await q.message.reply_text(
        f"Umechagua: {MOVIES[movie_id]}\n"
        f"Bei: TSh {PRICE}\n\n"
        f"Lipa kwa Tigo Pesa:\n"
        f"Namba: {PAY_NUMBER}\n"
        f"Jina: {PAY_NAME}\n\n"
        "Baada ya kulipa, tuma hapa screenshot au ujumbe wa muamala (SMS). "
        "Ukishakubaliwa utatumiwa filamu."
    )


async def on_proof(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id == ADMIN_ID:
        return
    data = load()
    movie_id = data["pending"].get(str(user.id))
    if not movie_id:
        await update.message.reply_text("Tuma /movies kuchagua filamu kwanza.")
        return
    order_id = str(data["next"])
    data["next"] += 1
    data["orders"][order_id] = {
        "user": user.id,
        "movie": movie_id,
        "status": "pending",
    }
    del data["pending"][str(user.id)]
    save(data)

    await context.bot.copy_message(
        ADMIN_ID, update.effective_chat.id, update.message.message_id
    )
    buttons = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Idhinisha", callback_data=f"ok:{order_id}"),
                InlineKeyboardButton("❌ Kataa", callback_data=f"no:{order_id}"),
            ]
        ]
    )
    await context.bot.send_message(
        ADMIN_ID,
        f"Oda #{order_id}\nMteja: {user.full_name} (@{user.username})\n"
        f"Filamu: {MOVIES[movie_id]}",
        reply_markup=buttons,
    )
    await update.message.reply_text(
        "Asante! Tunakagua malipo yako, subiri kidogo. ⏳"
    )


async def on_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if q.from_user.id != ADMIN_ID:
        await q.answer("Si ruhusa yako.", show_alert=True)
        return
    action, order_id = q.data.split(":")
    data = load()
    order = data["orders"].get(order_id)
    if not order or order["status"] != "pending":
        await q.answer("Oda hii imeshashughulikiwa.", show_alert=True)
        return

    if action == "no":
        order["status"] = "rejected"
        save(data)
        await context.bot.send_message(
            order["user"],
            "Samahani, malipo yako hayajathibitishwa. Wasiliana nasi au jaribu tena kupitia /movies.",
        )
        await q.answer("Imekataliwa")
        await q.edit_message_text(q.message.text + "\n\n❌ IMEKATALIWA")
        return

    f = data["files"].get(order["movie"])
    if not f:
        await q.answer(
            f"Hujapakia filamu namba {order['movie']} bado. Ipakie kwanza kisha bonyeza tena.",
            show_alert=True,
        )
        return

    caption = f"Hii hapa: {MOVIES[order['movie']]}. Asante! 🎬"
    if f["type"] == "video":
        await context.bot.send_video(order["user"], f["file_id"], caption=caption)
    else:
        await context.bot.send_document(order["user"], f["file_id"], caption=caption)
    order["status"] = "approved"
    save(data)
    await q.answer("Imetumwa")
    await q.edit_message_text(q.message.text + "\n\n✅ IMEIDHINISHWA NA KUTUMWA")


async def on_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    msg = update.message
    movie_id = (msg.caption or "").strip()
    if movie_id not in MOVIES:
        await msg.reply_text(
            "Weka namba ya filamu (1-6) kwenye caption ya video, kisha tuma tena."
        )
        return
    if msg.video:
        entry = {"file_id": msg.video.file_id, "type": "video"}
    else:
        entry = {"file_id": msg.document.file_id, "type": "document"}
    data = load()
    data["files"][movie_id] = entry
    save(data)
    await msg.reply_text(f"✅ Imehifadhiwa: {MOVIES[movie_id]}")


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("movies", movies))
    app.add_handler(CallbackQueryHandler(on_buy, pattern=r"^buy:"))
    app.add_handler(CallbackQueryHandler(on_decision, pattern=r"^(ok|no):"))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.ALL, on_upload))
    app.add_handler(
        MessageHandler((filters.TEXT & ~filters.COMMAND) | filters.PHOTO, on_proof)
    )
    app.run_polling()


if __name__ == "__main__":
    main()
