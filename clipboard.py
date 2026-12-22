"""Кроссплатформенная работа с буфером обмена без внешних зависимостей."""

import shutil
import subprocess
import sys


def _via_tkinter() -> "str | None":
    if sys.platform.startswith("win"):
        return None  # на Windows используем powershell/clip — tkinter может падать
    try:
        import tkinter as tk
    except Exception:
        return None
    try:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        return root.clipboard_get()
    except Exception:
        return None
    finally:
        try:
            root.destroy()
        except Exception:
            pass


def _platform_read() -> "str | None":
    if sys.platform.startswith("win"):
        exe = shutil.which("powershell") or shutil.which("pwsh")
        if exe:
            try:
                out = subprocess.run(
                    [exe, "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                    capture_output=True, text=True, timeout=15,
                )
                if out.returncode == 0:
                    return out.stdout
            except Exception:
                pass
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                capture_output=True, text=True, timeout=15,
            )
            if out.returncode == 0:
                return out.stdout
        except Exception:
            return None
        return None
    else:
        for cmd in (["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"],
                    ["xsel", "--clipboard", "--output"]):
            exe = shutil.which(cmd[0])
            if not exe:
                continue
            try:
                out = subprocess.run([exe, *cmd[1:]],
                                     capture_output=True, text=True, timeout=15)
                if out.returncode == 0:
                    return out.stdout
            except Exception:
                continue
        return None


def _platform_write(text: str) -> bool:
    if sys.platform.startswith("win"):
        try:
            proc = subprocess.run(["clip"], input=text, text=True,
                                  capture_output=True, timeout=15)
            return proc.returncode == 0
        except Exception:
            return False
    else:
        for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"],
                    ["xsel", "--clipboard", "--input"]):
            exe = shutil.which(cmd[0])
            if not exe:
                continue
            try:
                proc = subprocess.run([exe, *cmd[1:]], input=text,
                                      text=True, capture_output=True, timeout=15)
                if proc.returncode == 0:
                    return True
            except Exception:
                continue
        return False


def read_clipboard() -> "str | None":
    """Прочитать текст из буфера обмена. None, если буфер пуст/недоступен."""
    text = _platform_read()
    if text is None or not text.strip():
        text = _via_tkinter()
    return text


def write_clipboard(text: str) -> bool:
    """Записать текст в буфер обмена."""
    if _platform_write(text):
        return True
    if sys.platform.startswith("win"):
        return False  # tkinter на Windows может падать; powershell/clip уже пробовали
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
        return True
    except Exception:
        return False


def clipboard_available() -> bool:
    return read_clipboard() is not None
