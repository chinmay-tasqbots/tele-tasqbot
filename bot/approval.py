import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

# Per-chat asyncio queues
approval_queues = {}

def get_queue(chat_id):
    if chat_id not in approval_queues:
        approval_queues[chat_id] = asyncio.Queue()
    return approval_queues[chat_id]

async def send_approval(update, context, step, task_id):
    chat_id = update.effective_chat.id
    # Clear any old pending approvals
    q = get_queue(chat_id)
    while not q.empty():
        q.get_nowait()

    args_preview = str(step.get('args', {}))[:300]
    text = (
        f"🤖 Step {step['step']} of {step.get('total', '?')} — {step['description']}\n\n"
        f"Tool: {step['tool']}\n"
        f"Args: {args_preview}"
    )
    keyboard = [[
        InlineKeyboardButton('✅ Run it', callback_data=f"YES:{task_id}:{step['step']}"),
        InlineKeyboardButton('✏️ Modify', callback_data=f"MOD:{task_id}:{step['step']}"),
        InlineKeyboardButton('❌ Cancel', callback_data=f"NO:{task_id}:{step['step']}"),
    ]]
    await context.bot.send_message(
        chat_id, text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    logger.info(f"📤 Approval sent for step {step['step']}, waiting for button tap...")

async def wait_for_approval(chat_id, timeout=300):
    q = get_queue(chat_id)
    try:
        result = await asyncio.wait_for(q.get(), timeout=timeout)
        logger.info(f"✅ Got approval from queue: {result}")
        return result
    except asyncio.TimeoutError:
        logger.warning(f"⏰ Approval timed out for chat_id={chat_id}")
        return 'TIMEOUT'

async def handle_approval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.from_user.id
    data = query.data
    action = data.split(':')[0]

    logger.info(f"👤 Button tapped: {action} by chat_id={chat_id}")

    q = get_queue(chat_id)

    if action == 'YES':
        await query.edit_message_text(query.message.text + "\n\n✅ Approved!")
        await q.put('YES')
    elif action == 'NO':
        await query.edit_message_text(query.message.text + "\n\n❌ Cancelled.")
        await q.put('NO')
    elif action == 'MOD':
        await query.edit_message_text(query.message.text + "\n\n✏️ Send your modification.")
        await q.put('MODIFY')
