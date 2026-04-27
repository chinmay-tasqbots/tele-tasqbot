import subprocess
import sys

def tool_run_bash(command: str = "", **kwargs) -> dict:
    if not command:
        return {"ok": False, "error": "run_bash requires 'command' arg"}
    result = subprocess.run(
        command, shell=True, capture_output=True, text=True, timeout=60
    )
    output = result.stdout + result.stderr
    return {"ok": True, "output": output[:2000]}

def tool_run_python(script: str = "", code: str = "", **kwargs) -> dict:
    src = script or code
    if not src:
        return {"ok": False, "error": "run_python requires 'script' or 'code' arg"}
    result = subprocess.run(
        [sys.executable, "-c", src],
        capture_output=True, text=True, timeout=60
    )
    output = result.stdout + result.stderr
    return {"ok": True, "output": output[:2000]}

def tool_run_pip(package: str = "", packages: str = "", **kwargs) -> dict:
    pkg = package or packages
    if not pkg:
        return {"ok": False, "error": "run_pip requires 'package' arg"}
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", pkg, "--quiet"],
        capture_output=True, text=True, timeout=120
    )
    output = result.stdout + result.stderr
    return {"ok": True, "output": output[:1000]}

def tool_run_npm(command: str = "", **kwargs) -> dict:
    # Node.js is not installed — always fail gracefully
    return {"ok": False, "error": "Node.js/npm is not installed on this server. Use Python instead."}

def tool_system_info(**kwargs) -> dict:
    result = subprocess.run(
        "uname -a && python3 --version && pip3 --version && df -h / | tail -1",
        shell=True, capture_output=True, text=True
    )
    return {"ok": True, "output": result.stdout}
