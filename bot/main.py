import logging
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler
from config.settings import TELEGRAM_TOKEN
from bot.handlers import cmd_run, cmd_status, cmd_cancel, cmd_history
from bot.approval import handle_approval

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%H:%M:%S'
)

# Silence noisy httpx/telegram polling logs
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("telegram.vendor").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler('run',     cmd_run))
    app.add_handler(CommandHandler('status',  cmd_status))
    app.add_handler(CommandHandler('cancel',  cmd_cancel))
    app.add_handler(CommandHandler('history', cmd_history))
    app.add_handler(CallbackQueryHandler(handle_approval))
    logger.info("🤖 Bot started and polling...")
    app.run_polling()

if __name__ == '__main__':
    main()
