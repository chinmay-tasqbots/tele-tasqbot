import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN  = os.getenv('TELEGRAM_BOT_TOKEN')
GROQ_API_KEY    = os.getenv('GROQ_API_KEY')
VM_API_URL      = os.getenv('VM_API_URL', 'http://localhost:8888')
ALLOWED_CHAT_ID = int(os.getenv('CHAT_ID', '0'))

import os
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
