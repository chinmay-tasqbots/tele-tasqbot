import re
import json
import httpx
import logging
import asyncio
import os
from config.settings import GITHUB_TOKEN
from ai.prompts import PLANNER_SYSTEM_PROMPT
from config.whitelist import ALLOWED_TOOLS

logger = logging.getLogger(__name__)

# GitHub Models endpoint — free with Copilot subscription
GITHUB_MODELS_URL = "https://models.inference.ai.azure.com/chat/completions"

# Model fallback list — all available with GitHub Copilot
MODELS = [
    "gpt-4o-mini",           # fast, generous limits
    "gpt-4o",                # more capable
    "claude-3-5-haiku",      # Anthropic via GitHub
    "claude-3-7-sonnet",     # most capable
    "meta-llama-3.1-70b-instruct",  # open source fallback
]

FIX_PROMPT = """You are an AI agent executor fixing a failed step. Rules:
- Output ONLY a valid JSON array of steps. No markdown. No backticks.
- Node.js/npm NOT available. Use Python only.
- All file paths MUST be absolute: /home/ayush/agent-system/projects/...
- For browser_get_text ALWAYS use selector "body"
- In JSON strings, newlines MUST be written as \\n not actual newlines
- Fix the specific error and return corrected remaining steps as a JSON array"""


def get_project_context() -> str:
    projects_dir = "/home/ayush/agent-system/projects"
    if not os.path.exists(projects_dir):
        return "No projects created yet."
    lines = []
    for root, dirs, files in os.walk(projects_dir):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('venv', 'node_modules', '__pycache__')]
        for f in files:
            full = os.path.join(root, f)
            rel  = os.path.relpath(full, "/home/ayush/agent-system")
            lines.append(rel)
    if not lines:
        return "Projects directory exists but is empty."
    return "Existing project files:\n" + "\n".join(lines[:50])


async def github_call(system: str, user: str, retries: int = 3) -> str:
    """Call GitHub Models API — free with Copilot subscription."""
    if not GITHUB_TOKEN:
        raise RuntimeError("GITHUB_TOKEN not set in .env file")

    last_error = None
    for attempt, model in enumerate(MODELS):
        if attempt > 0:
            wait = 2 ** attempt
            logger.info(f"⏳ Retrying with model {model} after {wait}s...")
            await asyncio.sleep(wait)

        headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json"
        }
        body = {
            "model": model,
            "temperature": 0.1,
            "max_tokens": 2048,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user",   "content": user}
            ]
        }
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(GITHUB_MODELS_URL, headers=headers, json=body)
                if resp.status_code == 429:
                    retry_after = int(resp.headers.get("retry-after", 5))
                    logger.warning(f"429 on {model}, waiting {retry_after}s")
                    await asyncio.sleep(retry_after)
                    last_error = f"429 on {model}"
                    continue
                if resp.status_code in (401, 403):
                    raise RuntimeError(
                        f"GitHub token auth failed ({resp.status_code}). "
                        "Check your GITHUB_TOKEN in .env"
                    )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                if attempt > 0:
                    logger.info(f"✅ Succeeded with model: {model}")
                return content
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                last_error = str(e)
                continue
            raise
        except Exception as e:
            last_error = str(e)
            logger.error(f"github_call error on {model}: {e}")
            continue

    raise RuntimeError(f"All models failed. Last error: {last_error}")


def sanitize_json_string(raw: str) -> str:
    result = []
    in_string = False
    escape_next = False
    for ch in raw:
        if escape_next:
            result.append(ch)
            escape_next = False
        elif ch == '\\' and in_string:
            result.append(ch)
            escape_next = True
        elif ch == '"':
            in_string = not in_string
            result.append(ch)
        elif in_string and ch == '\n':
            result.append('\\n')
        elif in_string and ch == '\r':
            result.append('\\r')
        elif in_string and ch == '\t':
            result.append('\\t')
        else:
            result.append(ch)
    fixed = ''.join(result)
    fixed = re.sub(r',\s*([}\]])', r'\1', fixed)
    return fixed


def extract_json(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
    raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)
    raw = raw.strip()

    start = raw.find('{')
    end   = raw.rfind('}')
    if start != -1 and end != -1 and end > start:
        return sanitize_json_string(raw[start:end+1])

    start = raw.find('[')
    end   = raw.rfind(']')
    if start != -1 and end != -1:
        return sanitize_json_string(raw[start:end+1])

    return sanitize_json_string(raw)


def validate_and_fix_plan(plan: dict):
    if isinstance(plan, list):
        raise ValueError("Got array instead of plan object")
    assert "steps" in plan, "Plan missing 'steps'"
    assert "goal"  in plan, "Plan missing 'goal'"

    for step in plan["steps"]:
        if not isinstance(step, dict):
            continue
        assert "tool"        in step, f"Step missing 'tool': {step}"
        assert "description" in step, f"Step missing 'description': {step}"
        assert "step"        in step, f"Step missing step number: {step}"

        if "args" not in step or step["args"] is None:
            step["args"] = {}
        if step["tool"] not in ALLOWED_TOOLS:
            step["tool"] = "run_bash"
            step["args"] = {"command": "echo 'skipped unknown tool'"}
        if step["tool"] == "browser_get_text":
            step["args"]["selector"] = "body"

    plan["total_steps"] = len(plan["steps"])


async def create_plan(task: str) -> dict:
    context = get_project_context()
    full_task = f"{task}\n\nCurrent project context:\n{context}"

    raw = await github_call(PLANNER_SYSTEM_PROMPT, full_task)
    logger.debug(f"Raw response (first 600):\n{raw[:600]}")

    cleaned = extract_json(raw)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse failed: {e} — retrying with stricter prompt")
        retry_prompt = (
            "Return ONLY a valid JSON object, no other text. "
            "Newlines in string values must be \\n not actual newlines. Task:\n\n"
            + task +
            '\n\nFormat: {"goal":"short_goal","total_steps":2,"steps":['
            '{"step":1,"tool":"run_bash","description":"desc","args":{"command":"echo hello"}},'
            '{"step":2,"tool":"browser_screenshot","description":"done","args":{}}'
            ']}'
        )
        raw2 = await github_call(
            "Output ONLY valid compact JSON. Newlines in strings = \\n. No markdown.",
            retry_prompt
        )
        cleaned2 = extract_json(raw2)
        data = json.loads(cleaned2)

    validate_and_fix_plan(data)
    return data


async def fix_plan(goal: str, failed_step: dict, error: str, completed_steps: list, remaining_steps: list) -> list:
    user_msg = (
        f"Goal: {goal}\n"
        f"Completed: {[s.get('description','') for s in completed_steps]}\n"
        f"Failed step {failed_step.get('step')}: "
        f"tool={failed_step.get('tool')} args={json.dumps(failed_step.get('args', {}))}\n"
        f"Error: {error}\n"
        f"Remaining: {json.dumps(remaining_steps)}\n\n"
        f"Rules: no Node.js, absolute paths, browser_get_text selector='body', "
        f"newlines in strings = \\n\n"
        f"Return a JSON array of fixed remaining steps only."
    )

    logger.info(f"Asking AI to fix step {failed_step.get('step')}: {error[:80]}")
    raw = await github_call(FIX_PROMPT, user_msg)
    cleaned = extract_json(raw)

    if cleaned.strip().startswith('['):
        fixed_steps = json.loads(cleaned)
    else:
        data = json.loads(cleaned)
        fixed_steps = data.get("steps", remaining_steps)

    for step in fixed_steps:
        if not isinstance(step, dict):
            continue
        if "args" not in step or step["args"] is None:
            step["args"] = {}
        if step.get("tool") not in ALLOWED_TOOLS:
            step["tool"] = "run_bash"
            step["args"] = {"command": "echo 'skipped'"}
        if step.get("tool") == "browser_get_text":
            step["args"]["selector"] = "body"

    logger.info(f"AI returned {len(fixed_steps)} fixed steps")
    return fixed_steps
