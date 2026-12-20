"""Bot de Telegram para consultar Ipsesita.

El token se lee desde TELEGRAM_BOT_TOKEN o desde un archivo .env local.
Nunca lo escriba directamente en este archivo ni lo comparta.
"""
import logging
import os
import time
import asyncio
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from ipsesita import responder
from registro_interacciones import guardar
from graficos import generar_grafico

load_dotenv(Path(__file__).resolve().parent / ".env")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
INACTIVITY_SECONDS = int(os.getenv("INACTIVITY_SECONDS", "60"))
timers = {}


def schedule_inactivity_messages(chat_id, bot):
    previous = timers.pop(chat_id, None)
    if previous:
        previous.cancel()

    async def notify():
        try:
            await asyncio.sleep(INACTIVITY_SECONDS)
            await bot.send_message(chat_id=chat_id, text="¿Sigues ahí?")
            await asyncio.sleep(INACTIVITY_SECONDS)
            await bot.send_message(
                chat_id=chat_id,
                text="Gracias por consultar tus datos de cartera conmigo.",
            )
        except asyncio.CancelledError:
            pass
        finally:
            timers.pop(chat_id, None)

    timers[chat_id] = asyncio.create_task(notify())


async def inicio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Soy Ipsesita, agente de cartera de Super_ips. "
        "Escriba una pregunta en español o /preguntas para ver ejemplos."
    )


async def preguntas(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(responder("preguntas"))


async def consulta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message and update.message.text:
        pregunta = update.message.text
        inicio = time.perf_counter()
        palabras_grafico = ("grafica", "gráfica", "grafico", "gráfico", "graficas", "gráficas",
                            "dibuja", "dibujar", "diseño", "diseno", "esquema")
        if any(palabra in pregunta.lower() for palabra in palabras_grafico):
            ruta = generar_grafico(pregunta)
            respuesta = "Gráfico generado con los documentos de Super_ips."
            await update.message.reply_photo(photo=ruta.open("rb"), caption=respuesta)
        else:
            respuesta = responder(pregunta)
            for posicion in range(0, len(respuesta), 4000):
                await update.message.reply_text(respuesta[posicion:posicion + 4000])
        guardar(update.effective_user.id, pregunta, respuesta, time.perf_counter() - inicio)
        schedule_inactivity_messages(update.effective_chat.id, context.bot)


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token or token == "pegue_aqui_el_token_sin_comillas":
        raise SystemExit(
            "Falta TELEGRAM_BOT_TOKEN. Configure el token en .env o en la variable de entorno."
        )
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", inicio))
    app.add_handler(CommandHandler("preguntas", preguntas))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, consulta))
    print("Ipsesita conectado a Telegram. Presione Ctrl+C para detener.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
