import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from app.agente import AgenteDENUE

load_dotenv()

agente = AgenteDENUE()


def _usuarios_permitidos() -> set[int]:
    raw = os.getenv("TELEGRAM_USUARIOS_PERMITIDOS", "").strip()
    if not raw:
        return set()
    ids: set[int] = set()
    for parte in raw.split(","):
        parte = parte.strip()
        if parte.isdigit():
            ids.add(int(parte))
    return ids


def _max_mensajes() -> int:
    try:
        return int(os.getenv("MAX_MENSAJES", "6"))
    except ValueError:
        return 6


def _autorizado(user_id: int | None) -> bool:
    permitidos = _usuarios_permitidos()
    if not permitidos:
        return True
    return user_id is not None and user_id in permitidos


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not _autorizado(user.id if user else None):
        if update.message:
            await update.message.reply_text("No estás autorizado para usar este bot.")
        return

    if update.message:
        await update.message.reply_text(
            "Hola, soy el agente del DENUE para Tampico y Ciudad Madero. Envíame tu consulta."
        )


async def responder(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    user = update.effective_user
    user_id = user.id if user else 0
    if not _autorizado(user_id):
        await update.message.reply_text("No estás autorizado para usar este bot.")
        return

    limite = _max_mensajes()
    usados = int(context.user_data.get("mensajes_usados", 0))
    if limite > 0 and usados >= limite:
        await update.message.reply_text(f"Has alcanzado el límite de {limite} mensajes en esta sesión.")
        return

    context.user_data["mensajes_usados"] = usados + 1
    try:
        respuesta_texto = agente.preguntar(update.message.text.strip())
        if not respuesta_texto:
            respuesta_texto = "No pude generar una respuesta con los datos disponibles."
        await update.message.reply_text(respuesta_texto)
    except Exception as exc:
        await update.message.reply_text(f"Ocurrió un error al procesar la consulta ({type(exc).__name__}).")


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("Falta TELEGRAM_BOT_TOKEN en el archivo .env")

    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, responder))

    print("Bot de Telegram en ejecución. Presiona Ctrl+C para detener.")
    app.run_polling()


if __name__ == "__main__":
    main()
