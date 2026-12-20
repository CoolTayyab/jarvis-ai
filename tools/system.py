"""
Tools module for Jarvis
Handles file system operations, application control, and system automation
"""
import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Any, Tuple

from config.settings import COMMON_LOCATIONS


def log_error(message: str) -> None:
    """Log an error to the error log file"""
    from config.settings import ERROR_LOG_FILE
    try:
        with open(ERROR_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(message + "\n---\n")
    except Exception as e:
        print(f"[ERROR] Could not write to error log: {e}")


# ============================================
# PATH RESOLUTION
# ============================================

def resolve_existing_path(path: str) -> Tuple[str, bool]:
    """
    Try to find the actual path if it exists
    Returns (resolved_path, was_exact_match)
    """
    if os.path.exists(path):
        return path, True
    
    candidates = []
    stripped = path.strip()
    
    # Try removing common suffixes
    for word in ("folder", "file", "directory"):
        if stripped.lower().endswith(" " + word):
            candidates.append(stripped[: -(len(word) + 1)].strip())
        if stripped.lower().startswith(word + " "):
            candidates.append(stripped[len(word) + 1:].strip())
    
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate, False  # found it via fallback
    
    return path, True  # nothing found - report as-is


# ============================================
# FILE & FOLDER OPERATIONS
# ============================================

def create_folder(path: str) -> Tuple[bool, str]:
    """
    Create a folder
    
    Args:
        path: Folder path
    
    Returns:
        (success, message)
    """
    try:
        os.makedirs(path, exist_ok=True)
        msg = f"Folder created: {path}"
        print(f"[DONE] {msg}")
        return True, msg
    except Exception as e:
        msg = f"Could not create folder {path}: {e}"
        print(f"[ERROR] {msg}")
        log_error(f"create_folder({path}): {e}")
        return False, msg


def create_file(path: str, content: str = "") -> Tuple[bool, str]:
    """
    Create a file with optional content
    
    Args:
        path: File path
        content: File content
    
    Returns:
        (success, message)
    """
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        
        msg = f"File created: {path}"
        print(f"[DONE] {msg}")
        return True, msg
    except Exception as e:
        msg = f"Could not create file {path}: {e}"
        print(f"[ERROR] {msg}")
        log_error(f"create_file({path}): {e}")
        return False, msg


def create_webpage(folder: str, title: str, body_html: str) -> Tuple[bool, str]:
    """
    Create an HTML webpage
    
    Args:
        folder: Folder to create the website in
        title: HTML page title
        body_html: HTML body content
    
    Returns:
        (success, message)
    """
    try:
        os.makedirs(folder, exist_ok=True)
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ 
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    margin: 0;
    padding: 20px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
    color: #333;
  }}
  .container {{
    max-width: 1200px;
    margin: 0 auto;
    background: white;
    border-radius: 10px;
    padding: 40px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
  }}
  h1 {{ color: #2c3e50; margin-top: 0; }}
  h2, h3 {{ color: #34495e; }}
  a {{ color: #667eea; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
<div class="container">
{body_html}
</div>
</body>
</html>"""
        
        index_path = os.path.join(folder, "index.html")
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        msg = f"Webpage created: {index_path} (double-click to open in browser)"
        print(f"[DONE] {msg}")
        return True, msg
    except Exception as e:
        msg = f"Could not create webpage in {folder}: {e}"
        print(f"[ERROR] {msg}")
        log_error(f"create_webpage({folder}): {e}")
        return False, msg


# ============================================
# FILE OPERATIONS (DELETE, RENAME, MOVE)
# ============================================

def delete_path(path: str) -> Tuple[bool, str]:
    """
    Delete a file or folder (with safety checks)
    
    Args:
        path: Path to delete
    
    Returns:
        (success, message)
    """
    path = path.strip().strip("'\"")
    path, _ = resolve_existing_path(path)
    
    abs_target = os.path.abspath(path)
    abs_project = os.path.abspath(os.getcwd())
    
    # Safety check: don't delete project folder or its parent
    if abs_target == abs_project or abs_project.startswith(abs_target + os.sep):
        msg = "Refusing to delete the project folder or a parent of it (safety protection)"
        print(f"[BLOCKED] {msg}")
        return False, msg
    
    try:
        if not os.path.exists(path):
            msg = f"Not found: {path}"
            print(f"[ERROR] {msg}")
            return False, msg
        elif os.path.isdir(path):
            shutil.rmtree(path)
            msg = f"Deleted folder: {path}"
            print(f"[DONE] {msg}")
            return True, msg
        else:
            os.remove(path)
            msg = f"Deleted file: {path}"
            print(f"[DONE] {msg}")
            return True, msg
    except Exception as e:
        msg = f"Could not delete {path}: {e}"
        print(f"[ERROR] {msg}")
        log_error(f"delete_path({path}): {e}")
        return False, msg


def rename_path(old_path: str, new_path: str) -> Tuple[bool, str]:
    """
    Rename a file or folder
    
    Args:
        old_path: Current path
        new_path: New path
    
    Returns:
        (success, message)
    """
    old_path = old_path.strip().strip("'\"")
    old_path, _ = resolve_existing_path(old_path)
    new_path = new_path.strip().strip("'\"")
    
    try:
        if not os.path.exists(old_path):
            msg = f"Not found: {old_path}"
            print(f"[ERROR] {msg}")
            return False, msg
        
        os.rename(old_path, new_path)
        msg = f"Renamed {old_path} -> {new_path}"
        print(f"[DONE] {msg}")
        return True, msg
    except Exception as e:
        msg = f"Could not rename {old_path}: {e}"
        print(f"[ERROR] {msg}")
        log_error(f"rename_path({old_path}, {new_path}): {e}")
        return False, msg


# ============================================
# APPLICATION CONTROL
# ============================================

def open_app(app_name: str) -> Tuple[bool, str]:
    """
    Open ANY desktop application on the system (Kali, VirtualBox, any app, etc.)
    
    Args:
        app_name: Name, abbreviation, or path of the application
    
    Returns:
        (success, message)
    """
    app = app_name.strip().strip("'\"")
    
    # Map common app abbreviations and aliases
    app_aliases = {
        "vbox": "VirtualBox",
        "vmware": "VMware",
        "kali": "kali-linux",
        "wsl": "wsl",
        "putty": "putty",
        "winscp": "winscp",
        "blender": "blender",
        "vscode": "vscode",
        "code": "vscode",
        "vs": "Visual Studio",
        "chrome": "chrome",
        "firefox": "firefox",
        "edge": "msedge",
        "explorer": "explorer",
        "calc": "calc",
        "notepad": "notepad",
        "paint": "mspaint",
        "word": "winword",
        "excel": "excel",
        "powershell": "powershell",
        "cmd": "cmd",
        "terminal": "wt",
    }
    
    # Check if it's an alias and replace
    app_lower = app.lower()
    if app_lower in app_aliases:
        app = app_aliases[app_lower]
    
    try:
        # Try os.startfile first (Windows native, supports app names and full paths)
        os.startfile(app)
        msg = f"Opening: {app}"
        print(f"[DONE] {msg}")
        return True, msg
    except Exception as e1:
        try:
            # Try subprocess with 'start' command (also handles app names and paths)
            subprocess.Popen(f'start "" "{app}"', shell=True)
            msg = f"Opening: {app}"
            print(f"[DONE] {msg}")
            return True, msg
        except Exception as e2:
            try:
                # Try direct execution with Popen (for full paths or commands)
                subprocess.Popen(app)
                msg = f"Opening: {app}"
                print(f"[DONE] {msg}")
                return True, msg
            except Exception as e3:
                msg = f"Could not open '{app}' - application may not be installed or accessible"
                print(f"[ERROR] {msg}")
                log_error(f"open_app({app}): {e1} / {e2} / {e3}")
                return False, msg


def open_website(url: str) -> Tuple[bool, str]:
    """
    Open a website in the default browser with automatic protocol detection
    
    Args:
        url: Website URL
    
    Returns:
        (success, message)
    """
    url = url.strip().strip("'\"")
    
    # Ensure URL has protocol
    if not url.startswith(("http://", "https://", "ftp://", "file://")):
        url = "https://" + url
    
    try:
        # Try os.startfile first (Windows native, fastest)
        os.startfile(url)
        msg = f"Opening website: {url}"
        print(f"[DONE] {msg}")
        return True, msg
    except Exception as e1:
        # Fallback: use webbrowser module (more reliable cross-platform)
        try:
            import webbrowser
            webbrowser.open(url)
            msg = f"Opening website: {url} (via browser module)"
            print(f"[DONE] {msg}")
            return True, msg
        except Exception as e2:
            msg = f"Could not open {url}"
            print(f"[ERROR] {msg}: {e1} / {e2}")
            log_error(f"open_website({url}): {e1} / {e2}")
            return False, msg


# ============================================
# UTILITY FUNCTIONS
# ============================================

def describe_action(action: str, params: Dict[str, Any]) -> str:
    """
    Create a human-readable description of an action for confirmation
    
    Args:
        action: Action name
        params: Action parameters
    
    Returns:
        Description string
    """
    if action == "delete_path":
        raw_path = params.get("path", "").strip().strip("'\"")
        resolved, exact = resolve_existing_path(raw_path)
        abs_path = os.path.abspath(resolved)
        if exact:
            return f"delete '{abs_path}'"
        else:
            return (f"delete '{abs_path}' -- NOTE: you said '{raw_path}', which doesn't exist exactly. "
                   f"This is my closest guess. Please double-check this is what you want to delete")
    
    if action == "rename_path":
        raw_path = params.get("old_path", "").strip().strip("'\"")
        resolved, exact = resolve_existing_path(raw_path)
        abs_path = os.path.abspath(resolved)
        new_path = params.get("new_path", "")
        if exact:
            return f"rename '{abs_path}' to '{new_path}'"
        else:
            return (f"rename '{abs_path}' to '{new_path}' -- NOTE: you said '{raw_path}', "
                   f"which doesn't exist exactly. This is my closest guess -- please double-check")
    
    return action
