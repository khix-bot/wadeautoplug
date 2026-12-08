import os
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

logging.basicConfig(level=logging.INFO)

source_chat = None
message_id = None
destinations = set()
forwarding = False


def authorized(update):
    return update.effective_user.id == ADMIN_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update):
        return

    await update.message.reply_text(
        "🔥 TOBBY AUTO PLUG\n\n"
        "/set <source> <message_id>\n"
        "/adddest <group_id>\n"
        "/list\n"
        "/startforward\n"
        "/stop\n"
    )


async def set_message(update, context):
    global source_chat, message_id

    if not authorized(update):
        return

    if len(context.args) != 2:
        await update.message.reply_text(
            "Usage: /set @channel message_id"
        )
        return

    source_chat = context.args[0]

    try:
        message_id = int(context.args[1])
    except ValueError:
        await update.message.reply_text("Invalid message ID.")
        return

    await update.message.reply_text(
        f"✅ Selected message!\n"
        f"Source: {source_chat}\n"
        f"Message ID: {message_id}"
    )


async def adddest(update, context):
    if not authorized(update):
        return

    if len(context.args) != 1:
        await update.message.reply_text(
            "Usage: /adddest group_id"
        )
        return

    destinations.add(context.args[0])

    await update.message.reply_text("✅ Destination added!")


async def show_list(update, context):
    if not authorized(update):
        return

    await update.message.reply_text(
        f"Source: {source_chat}\n"
        f"Message: {message_id}\n"
        f"Destinations: {', '.join(destinations) or 'None'}\n"
        f"Status: {'ON' if forwarding else 'OFF'}"
    )


async def repeat_forward(context):
    if not source_chat or not message_id:
        return

    for destination in list(destinations):
        try:
            await context.bot.forward_message(
                chat_id=destination,
                from_chat_id=source_chat,
                message_id=message_id
            )
            logging.info(f"Forwarded to {destination}")

        except Exception as error:
            logging.error(
                f"Failed for {destination}: {error}"
            )


async def start_forward(update, context):
    global forwarding

    if not authorized(update):
        return

    if not source_chat or not message_id or not destinations:
        await update.message.reply_text(
            "Set a source message and destination first!"
        )
        return

    if forwarding:
        await update.message.reply_text("Already running!")
        return

    context.job_queue.run_repeating(
        repeat_forward,
        interval=900,
        first=0,
        name="auto_forward"
    )

    forwarding = True

    await update.message.reply_text(
        "🚀 AUTO FORWARD STARTED!\n"
        "Interval: 15 minutes."
    )


async def stop_forward(update, context):
    global forwarding

    if not authorized(update):
        return

    jobs = context.job_queue.get_jobs_by_name("auto_forward")

    for job in jobs:
        job.schedule_removal()

    forwarding = False

    await update.message.reply_text(
        "🛑 Auto forwarding stopped."
    )


def main():
    if not TOKEN or ADMIN_ID == 0:
        raise ValueError("Set BOT_TOKEN and ADMIN_ID first!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("set", set_message))
    app.add_handler(CommandHandler("adddest", adddest))
    app.add_handler(CommandHandler("list", show_list))
    app.add_handler(CommandHandler("startforward", start_forward))
    app.add_handler(CommandHandler("stop", stop_forward))

    print("TOBBY AUTO PLUG is running!")
    app.run_polling()


if __name__ == "__main__":
    main()
