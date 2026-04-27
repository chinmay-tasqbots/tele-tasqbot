import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
ANTHROPIC_KEY  = os.getenv('ANTHROPIC_API_KEY')
VM_API_URL     = os.getenv('VM_API_URL', 'http://localhost:8888')
ALLOWED_CHAT_ID = int(os.getenv('CHAT_ID', '0'))
