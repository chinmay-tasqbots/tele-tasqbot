import os
import asyncio
from config.whitelist import ALLOWED_TOOLS
from executor.file_tools import (
    tool_create_file, tool_edit_file, tool_read_file,
    tool_delete_file, tool_list_directory
)
from executor.script_tools import (
    tool_run_bash, tool_run_python, tool_run_pip,
    tool_run_npm, tool_system_info
)
from executor.browser_tools import (
    tool_browser_navigate, tool_browser_click, tool_browser_fill,
    tool_browser_get_text, tool_browser_screenshot, tool_browser_wait
)

os.makedirs("screenshots", exist_ok=True)

# Sync tools — wrapped in executor to avoid blocking asyncio
SYNC_TOOLS = {
    "create_file":    tool_create_file,
    "edit_file":      tool_edit_file,
    "read_file":      tool_read_file,
    "delete_file":    tool_delete_file,
    "list_directory": tool_list_directory,
    "run_bash":       tool_run_bash,
    "run_python":     tool_run_python,
    "run_pip":        tool_run_pip,
    "run_npm":        tool_run_npm,
    "system_info":    tool_system_info,
}

# Async tools — called directly with await
ASYNC_TOOLS = {
    "browser_navigate":   tool_browser_navigate,
    "browser_click":      tool_browser_click,
    "browser_fill":       tool_browser_fill,
    "browser_get_text":   tool_browser_get_text,
    "browser_screenshot": tool_browser_screenshot,
    "browser_wait":       tool_browser_wait,
    "screenshot":         tool_browser_screenshot,
}

async def run_step(step: dict) -> dict:
    tool = step.get("tool")
    args = step.get("args", {})

    if tool not in ALLOWED_TOOLS:
        return {"ok": False, "error": f"Blocked tool: {tool}"}

    try:
        if tool in ASYNC_TOOLS:
            fn = ASYNC_TOOLS[tool]
            result = await fn(**args) if args else await fn()
        elif tool in SYNC_TOOLS:
            fn = SYNC_TOOLS[tool]
            # Run sync in thread pool so asyncio loop stays free
            loop = asyncio.get_event_loop()
            if args:
                result = await loop.run_in_executor(None, lambda: fn(**args))
            else:
                result = await loop.run_in_executor(None, fn)
            if isinstance(result, str):
                result = {"ok": True, "output": result}
        else:
            return {"ok": False, "error": f"Tool not implemented: {tool}"}

        if not isinstance(result, dict):
            result = {"ok": True, "output": str(result)}
        return result

    except Exception as e:
        return {"ok": False, "error": str(e)}
