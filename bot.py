import os
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Karibu BABA JOY MOVIES! 🎬\nAndika /movies kuona orodha ya filamu."
    )

async def movies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Orodha ya filamu itaonekana hapa hivi karibuni.")

app = Application.builder().token(os.environ["BOT_TOKEN"]).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("movies", movies))
app.run_polling()
