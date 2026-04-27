import os
import pathlib

BASE = "/home/ayush/agent-system"

def _validate_path(path: str) -> str:
    """Ensure path is absolute and sensible. Fix common LLM mistakes."""
    if not path:
        raise ValueError("File path cannot be empty")
    p = path.strip()
    # Reject bare dots or just a directory name without filename
    if p in (".", "./", "/"):
        raise ValueError(f"Invalid path '{p}' — must be a full file path like /home/ayush/agent-system/projects/myapp/main.py")
    # Fix relative paths by prepending base
    if not p.startswith("/"):
        p = os.path.join(BASE, p)
    # Check it looks like a file (has extension or explicit filename)
    final = pathlib.Path(p)
    return str(final)

def tool_create_file(path: str = "", content: str = "", type: str = "file", **kwargs) -> dict:
    if not path:
        return {"ok": False, "error": "create_file requires 'path' arg with full absolute path"}
    try:
        p = pathlib.Path(_validate_path(path))
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    
    if type == "directory":
        p.mkdir(parents=True, exist_ok=True)
        return {"ok": True, "output": f"Created directory: {p}"}
    
    # If path looks like a directory (no suffix), refuse
    if not p.suffix and not content:
        return {"ok": False, "error": f"Path '{path}' looks like a directory. Provide a filename with extension."}
    
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return {"ok": True, "output": f"Created file: {p}"}

def tool_edit_file(path: str = "", content: str = "", **kwargs) -> dict:
    if not path:
        return {"ok": False, "error": "edit_file requires 'path' arg"}
    try:
        p = pathlib.Path(_validate_path(path))
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return {"ok": True, "output": f"Edited file: {p}"}

def tool_read_file(path: str = "", **kwargs) -> dict:
    if not path:
        return {"ok": False, "error": "read_file requires 'path' arg"}
    try:
        p = pathlib.Path(_validate_path(path))
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    if not p.exists():
        return {"ok": False, "error": f"File not found: {p}"}
    return {"ok": True, "output": p.read_text()[:3000]}

def tool_delete_file(path: str = "", **kwargs) -> dict:
    if not path:
        return {"ok": False, "error": "delete_file requires 'path' arg"}
    try:
        p = pathlib.Path(_validate_path(path))
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    if not p.exists():
        return {"ok": False, "error": f"File not found: {p}"}
    p.unlink()
    return {"ok": True, "output": f"Deleted: {p}"}

def tool_list_directory(path: str = ".", **kwargs) -> dict:
    try:
        p = pathlib.Path(path if path != "." else BASE)
    except Exception:
        p = pathlib.Path(BASE)
    if not p.exists():
        return {"ok": False, "error": f"Directory not found: {p}"}
    items = sorted(p.iterdir())
    return {"ok": True, "output": "\n".join(str(i) for i in items) or "Empty directory"}
