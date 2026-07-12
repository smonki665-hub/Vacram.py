"""
Bot Telegram connecté à Claude (Anthropic).
Répond à tes messages et t'aide dans tes tâches.

INSTALLATION:
    pip install python-telegram-bot anthropic

VARIABLES D'ENVIRONNEMENT (à définir sur Railway ou ton serveur):
    TELEGRAM_TOKEN   -> le token donné par @BotFather
    ANTHROPIC_API_KEY -> ta clé API Anthropic (console.anthropic.com)
"""

import os
import logging
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
import anthropic

logging.basicConfig(level=logging.INFO)

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# Mémoire de conversation simple, par utilisateur (perdue si le bot redémarre)
conversations = {}

SYSTEM_PROMPT = (
    "Tu es un assistant personnel sur Telegram qui aide l'utilisateur "
    "dans ses tâches quotidiennes : organisation, rappels, réponses rapides, "
    "brainstorming. Réponds de façon concise et utile, en français sauf si "
    "on te parle dans une autre langue."
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conversations[update.effective_chat.id] = []
    await update.message.reply_text(
        "Salut ! Je suis ton assistant. Dis-moi ce dont tu as besoin.\n\n"
        "Commandes: /new pour repartir de zéro."
    )


async def new_session(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conversations[update.effective_chat.id] = []
    await update.message.reply_text("✅ Nouvelle session démarrée.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_text = update.message.text

    history = conversations.setdefault(chat_id, [])
    history.append({"role": "user", "content": user_text})

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=history,
        )
        reply_text = response.content[0].text
        history.append({"role": "assistant", "content": reply_text})

        # Garde l'historique raisonnable (20 derniers messages)
        if len(history) > 20:
            conversations[chat_id] = history[-20:]

        await update.message.reply_text(reply_text)

    except Exception as e:
        logging.error(f"Erreur API: {e}")
        await update.message.reply_text(
            "⚠️ Erreur lors du traitement. Réessaie, ou envoie /new."
        )


def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("new", new_session))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()


if __name__ == "__main__":
    main()
