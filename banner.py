"""ASCII-баннер программы. Текст берётся из banner.txt рядом с пакетом
или из текущей директории; иначе — встроенный заглушка."""

import os

_FALLBACK = r"""
 __   __ _ __                       ____                  _
\ \ / /(_) |__   ___ _ __ ___   ___|  _ \ __ _ _ __   ___| |_ _   _ _ __
 \ V / | | '_ \ / _ \ '_ ` _ \ / _ \ |_) / _` | '_ \ / __| __| | | | '_ \
  | |  | | | | |  __/ | | | | |  __/  __/ (_| | | | | (__| |_| |_| | | | |
  |_|  |_|_| |_|\___|_| |_| |_|\___|_|   \__,_|_| |_|\___|\__|\__,_|_| |_|
"""


def load_banner() -> str:
    for path in (
        os.path.join(os.path.dirname(__file__), "banner.txt"),
        os.path.join(os.getcwd(), "banner.txt"),
    ):
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read().strip("\n")
            if text.strip():
                return text
        except OSError:
            continue
    return _FALLBACK.strip("\n")


def print_banner() -> None:
    print(load_banner())
