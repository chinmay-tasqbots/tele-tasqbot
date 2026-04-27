ALLOWED_TOOLS = {
    'create_file', 'edit_file', 'read_file',
    'delete_file', 'list_directory',
    'run_python', 'run_bash', 'run_pip', 'run_npm',
    'browser_navigate', 'browser_click', 'browser_fill',
    'browser_get_text', 'browser_screenshot', 'browser_wait',
    'screenshot', 'system_info',
}

BLOCKED_PATTERNS = [
    'os.system', 'subprocess.call', 'eval(',
    'exec(', 'rm -rf', '__import__', 'socket.',
]
