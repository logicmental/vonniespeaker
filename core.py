"""Ядро обработки текста: удаление настраиваемого набора символов."""

import re

# Гласные русского алфавита (строчные и прописные)
DEFAULT_CHARS = "аеёиоуыэюяАЕЁИОУЫЭЮЯ"

_WORD_RE = re.compile(r"\w+", re.UNICODE)


def remove_chars(text: str, chars: str) -> str:
    """Удалить все символы из `chars` из текста."""
    if not chars or not text:
        return text
    return text.translate(str.maketrans("", "", chars))


def remove_chars_from_words(text: str, chars: str) -> str:
    """Удалить символы только внутри слов, не трогая знаки препинания и т.п.

    Символы из `chars`, встречающиеся вне слов (например, в коде или URL),
    сохраняются. Для посимвольного удаления используйте remove_chars().
    """
    if not chars or not text:
        return text
    table = str.maketrans("", "", chars)

    def _sub(match: re.Match) -> str:
        return match.group(0).translate(table)

    return _WORD_RE.sub(_sub, text)


def detect_encoding(path: str) -> str:
    """Определяет кодировку файла: utf-8-sig -> utf-8 -> cp1251 -> utf-16."""
    with open(path, "rb") as f:
        sample = f.read(8192)
    if sample.startswith(b"\xff\xfe") or sample.startswith(b"\xfe\xff"):
        return "utf-16"
    for enc in ("utf-8-sig", "utf-8"):
        try:
            sample.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    try:
        sample.decode("cp1251")
        return "cp1251"
    except UnicodeDecodeError:
        return "utf-8"


def iter_lines_without_chars(path, chars: str, from_words: bool = False):
    """Потоково обрабатывает файл построчно (безопасно для больших файлов)."""
    func = remove_chars_from_words if from_words else remove_chars
    enc = detect_encoding(path)
    with open(path, "r", encoding=enc, errors="replace", newline="") as f:
        for line in f:
            yield func(line, chars)
