import logging
import asyncio
from telegram import Update
from telegram.ext import ContextTypes
from ai.planner import create_plan, fix_plan
from executor.runner import run_step
from bot.approval import send_approval, wait_for_approval
from memory.store import save_task, save_step, update_task_status, get_recent_tasks
from config.settings import ALLOWED_CHAT_ID

logger = logging.getLogger(__name__)

MAX_RETRIES = 3

AUTO_APPROVE = {
    "browser_navigate", "browser_screenshot", "browser_get_text",
    "browser_wait", "read_file", "list_directory", "system_info", "screenshot",
    "create_file", "edit_file"
}

async def cmd_run(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id != ALLOWED_CHAT_ID:
        await update.message.reply_text('Unauthorised.')
        return
    task = ' '.join(context.args)
    if not task:
        await update.message.reply_text('Usage: /run <task>')
        return
    asyncio.create_task(run_task(update, context, task))

async def run_task(update, context, task):
    chat_id = update.effective_chat.id
    await update.message.reply_text(f'🧠 Planning: {task}...')

    try:
        plan = await create_plan(task)
        logger.info(f"Plan: {plan['goal']} — {plan['total_steps']} steps")
    except Exception as e:
        logger.error(f"Planning failed: {e}", exc_info=True)
        await update.message.reply_text(f'❌ Planning failed: {e}')
        return

    task_id = save_task(plan['goal'], chat_id)
    goal = plan['goal']
    total = plan['total_steps']
    await update.message.reply_text(f"📋 {goal} — {total} steps")

    steps = plan['steps']
    completed = []
    step_index = 0

    while step_index < len(steps):
        step = steps[step_index]
        step['total'] = len(steps)
        tool = step['tool']
        logger.info(f"Step {step['step']}/{len(steps)}: {tool} — {step['description']}")

        # Approval logic
        if tool in AUTO_APPROVE:
            await update.message.reply_text(f"⚡ Step {step['step']}: {step['description']}")
            approval = 'YES'
        else:
            await send_approval(update, context, step, task_id)
            approval = await wait_for_approval(chat_id, timeout=300)
            logger.info(f"Decision: {approval}")

        if approval in ('NO', 'TIMEOUT'):
            await update.message.reply_text('❌ Task cancelled.')
            update_task_status(task_id, 'cancelled')
            return

        # Execute step with auto-retry loop
        retry_count = 0
        success = False

        while not success and retry_count <= MAX_RETRIES:
            result = await run_step(step)

            if result.get('ok'):
                success = True
                output = str(result.get('output', result.get('text', '')))[:300]
                if output.strip():
                    await update.message.reply_text(f"✅ Step {step['step']} done\n{output}")
                else:
                    await update.message.reply_text(f"✅ Step {step['step']} done")

                if 'screenshot' in result:
                    try:
                        with open(result['screenshot'], 'rb') as f:
                            await context.bot.send_photo(chat_id, f)
                    except Exception as e:
                        logger.warning(f"Screenshot send failed: {e}")

                completed.append({
                    "step": step['step'],
                    "tool": tool,
                    "description": step['description'],
                    "result": "success"
                })

            else:
                error = result.get('error', 'Unknown error')
                retry_count += 1
                logger.error(f"❌ Step {step['step']} failed (attempt {retry_count}): {error}")

                if retry_count <= MAX_RETRIES:
                    await update.message.reply_text(
                        f"❌ Step {step['step']} failed:\n`{error}`\n\n"
                        f"🔧 Asking AI to fix... (attempt {retry_count}/{MAX_RETRIES})"
                    )

                    try:
                        remaining = steps[step_index:]
                        fixed_steps = await fix_plan(goal, step, error, completed, remaining)

                        # Renumber fixed steps
                        base = step['step']
                        for i, s in enumerate(fixed_steps):
                            s['step'] = base + i

                        # Replace remaining steps with fixed ones
                        steps = steps[:step_index] + fixed_steps
                        step = steps[step_index]
                        step['total'] = len(steps)
                        tool = step['tool']

                        await update.message.reply_text(
                            f"🔄 Plan updated — retrying with: `{step['tool']}`\n{step['description']}"
                        )
                    except Exception as fix_err:
                        logger.error(f"Fix failed: {fix_err}")
                        await update.message.reply_text(f"⚠️ Could not auto-fix: {fix_err}\nSkipping step.")
                        break
                else:
                    await update.message.reply_text(
                        f"🚫 Step {step['step']} failed after {MAX_RETRIES} attempts. Skipping.\nError: {error}"
                    )
                    break

        step_index += 1

    update_task_status(task_id, 'done')
    await update.message.reply_text(f'🎉 Done: {goal}')

async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tasks = get_recent_tasks(1)
    if not tasks:
        await update.message.reply_text('No tasks yet.')
        return
    t = tasks[0]
    await update.message.reply_text(f'{t["goal"]} — {t["status"]}')

async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from bot.approval import get_queue
    q = get_queue(update.effective_chat.id)
    await q.put('NO')
    await update.message.reply_text('⛔ Cancelling...')

async def cmd_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tasks = get_recent_tasks(5)
    if not tasks:
        await update.message.reply_text('No history yet.')
        return
    await update.message.reply_text('\n'.join(f"{t['id']}. {t['goal']} — {t['status']}" for t in tasks))
