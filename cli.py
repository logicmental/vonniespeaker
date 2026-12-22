"""Консольный интерфейс vonniespeaker."""

import argparse
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")

from . import __version__, banner, clipboard, core

CONFIG_NAMES = ("vonniespeaker.json", "config.json")


def load_config() -> dict:
    """Читает конфиг: ./vonniespeaker.json, затем ./config.json."""
    for name in CONFIG_NAMES:
        path = os.path.join(os.getcwd(), name)
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if isinstance(cfg, dict):
                    return cfg
            except Exception as exc:
                print(f"[!] Не удалось прочитать {name}: {exc}", file=sys.stderr)
    return {}


def resolve_chars(cli_chars, cfg, mode: str = "raw") -> str:
    """Определяет набор удаляемых символов.

    Приоритет: --chars > конфиг > символы по умолчанию.
    mode='raw' — символы из --chars/конфига используются как есть,
    mode='presets' — поддерживаются именованные пресеты ('vowels', 'digits').
    """
    raw = cli_chars if cli_chars is not None else cfg.get("chars")
    if raw is None:
        return core.DEFAULT_CHARS
    if isinstance(raw, list):
        raw = "".join(str(x) for x in raw)
    raw = str(raw)

    if mode == "presets":
        presets = {
            "vowels": core.DEFAULT_CHARS,
            "digits": "0123456789",
            "spaces": " \t\n\r",
            "punctuation": "!?.,;:()[]{}\"'«»—–-",
        }
        if raw.lower() in presets:
            return presets[raw.lower()]
        if raw.lower() in ("all", "any", "*"):
            return "".join(chr(c) for c in range(1, 0x110000)
                           if not chr(c).isspace() or "space" in cfg)
    return raw


def process_text(text: str, chars: str, from_words: bool = False) -> str:
    func = core.remove_chars_from_words if from_words else core.remove_chars
    return func(text, chars)


def _out_path_for(src: str, suffix=".txt") -> str:
    base, _ = os.path.splitext(src)
    return base + ".vonnie" + suffix


def cmd_file(args, chars: str) -> int:
    if not os.path.isfile(args.input):
        print(f"[!] Файл не найден: {args.input}", file=sys.stderr)
        return 1
    out = args.output
    if out is None:
        out = args.input if args.inplace else _out_path_for(args.input)
    try:
        if args.inplace:
            tmp = out + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="") as w:
                for line in core.iter_lines_without_chars(args.input, chars, args.words_only):
                    w.write(line)
            os.replace(tmp, out)
        elif args.output:
            with open(args.input, "r", encoding="utf-8", errors="replace", newline="") as r, \
                 open(out, "w", encoding="utf-8", newline="") as w:
                for line in core.iter_lines_without_chars(args.input, chars, args.words_only):
                    w.write(line)
        else:
            for line in core.iter_lines_without_chars(args.input, chars, args.words_only):
                sys.stdout.write(line)
        if out and out != args.input and not args.inplace and not args.output:
            pass
        elif out:
            print(f"[+] Результат записан в: {out}")
        return 0
    except OSError as exc:
        print(f"[!] Ошибка ввода-вывода: {exc}", file=sys.stderr)
        return 1


def cmd_clipboard(args, chars: str) -> int:
    text = clipboard.read_clipboard()
    if text is None or not text.strip():
        print("[!] Буфер обмена пуст или недоступен.", file=sys.stderr)
        return 1
    result = process_text(text, chars, args.words_only)
    if args.copy:
        if clipboard.write_clipboard(result):
            print("[+] Результат скопирован в буфер обмена.")
        else:
            print(result)
            print("[!] Не удалось записать в буфер — результат выведен выше.", file=sys.stderr)
    else:
        sys.stdout.write(result)
        if result and not result.endswith("\n"):
            sys.stdout.write("\n")
    return 0


def cmd_stdin(args, chars: str) -> int:
    text = sys.stdin.read()
    if not text:
        print("[!] Пустой ввод из stdin.", file=sys.stderr)
        return 1
    sys.stdout.write(process_text(text, chars, args.words_only))
    return 0


INTERACTIVE_HELP = """\
Доступные команды (вводятся с символа !):
  !help              показать этот список команд
  !exit, !quit       выйти из программы
  !banner            показать ASCII-баннер ещё раз
  !chars [набор]     показать или задать удаляемые символы
                     примеры: !chars аеиоуыэюя  !chars digits  !chars "абв123"
  !words [on|off]    режим "только слова" вкл/выкл (без аргумента — переключить)
  !clip [copy]       обработать текст из буфера обмена;
                     с аргументом copy — записать результат обратно в буфер
  !file <путь>       обработать файл .txt/.md и вывести результат
  !file edit <путь>  отредактировать файл на месте (перезаписать результатом)
  !clear             очистить экран
  !version           показать версию

Любая строка без "!" обрабатывается сразу: символы удаляются,
результат печатается в следующей строке. Если ввести путь к
существующему файлу (.txt/.md) — он будет обработан автоматически.
"""


def _interactive_help() -> None:
    print(INTERACTIVE_HELP)


def _handle_command(line: str, state: dict) -> bool:
    """Обрабатывает интерактивную команду. False — выйти из REPL."""
    cmdline = line[1:].strip()
    if not cmdline:
        _interactive_help()
        return True
    parts = cmdline.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("help", "h", "?"):
        _interactive_help()
    elif cmd == "banner":
        banner.print_banner()
    elif cmd in ("exit", "quit", "q"):
        return False
    elif cmd == "version":
        print(f"vonniespeaker {__version__}")
    elif cmd == "clear":
        os.system("cls" if os.name == "nt" else "clear")
    elif cmd == "chars":
        if not arg:
            print(f"Текущий набор символов: {state['chars']!r}")
        else:
            state["chars"] = resolve_chars(arg, {}, mode="presets")
            print(f"Набор символов изменён: {state['chars']!r}")
    elif cmd in ("words", "words-only", "wordsonly"):
        if arg.lower() in ("on", "вкл", "1", "true", "yes", "да"):
            state["words_only"] = True
        elif arg.lower() in ("off", "выкл", "0", "false", "no", "нет"):
            state["words_only"] = False
        else:
            state["words_only"] = not state["words_only"]
        print(f"Режим 'только слова': {'вкл' if state['words_only'] else 'выкл'}")
    elif cmd == "clip":
        text = clipboard.read_clipboard()
        if text is None or not text.strip():
            print("[!] Буфер обмена пуст или недоступен.")
        else:
            result = process_text(text, state["chars"], state["words_only"])
            if arg.lower() == "copy":
                if clipboard.write_clipboard(result):
                    print("[+] Результат записан в буфер обмена.")
                else:
                    print(result)
                    print("[!] Не удалось записать в буфер — результат выше.")
            else:
                sys.stdout.write(result)
                if result and not result.endswith("\n"):
                    sys.stdout.write("\n")
    elif cmd == "file":
        edit_mode = arg.lower().startswith("edit ")
        if edit_mode:
            arg = arg[5:].strip()
        arg = arg.strip('"').strip("'")
        if not arg:
            print("[!] Укажите путь: !file <путь к .txt/.md>")
        elif not os.path.isfile(arg):
            print(f"[!] Файл не найден: {arg}")
            print("[!] Если путь содержит пробелы — заключите его в кавычки.")
        elif edit_mode:
            tmp = arg + ".tmp"
            try:
                with open(tmp, "w", encoding="utf-8", newline="") as w:
                    for out_line in core.iter_lines_without_chars(
                            arg, state["chars"], state["words_only"]):
                        w.write(out_line)
                os.replace(tmp, arg)
                print(f"[+] Файл успешно отредактирован: {arg}")
            except OSError as exc:
                print(f"[!] Ошибка записи файла: {exc}")
        else:
            for out_line in core.iter_lines_without_chars(
                    arg, state["chars"], state["words_only"]):
                sys.stdout.write(out_line)
    elif cmd == "vegmao":
        phrase = "и пусть мир был тебе вонни пухом, пусть небо будет мягким"
        print(process_text(phrase, state["chars"], state["words_only"]))
    elif cmd == "secrethelp":
        print("Секретные команды:")
        print("  !vegmao       — вечная память")
        print("  !secrethelp   — этот список")
    else:
        print(f"[!] Неизвестная команда '!{cmd}'. Введите !help для списка.")
    return True


def cmd_interactive(args, chars: str) -> int:
    state = {"chars": chars, "words_only": args.words_only,
             "tty": sys.stdin.isatty()}
    if state["tty"]:
        banner.print_banner()
    hint = "Введите текст — результат появится сразу. Команды: !help, !exit."
    print(process_text(hint, chars, args.words_only))
    while True:
        try:
            line = input("vonnie> " if state["tty"] else "")
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            continue
        if not line.strip():
            continue
        if state["tty"] and line.startswith("!"):
            if not _handle_command(line, state):
                break
            continue
        candidate = line.strip().strip('"').strip("'")
        if state["tty"] and candidate and os.path.isfile(candidate):
            # введён путь к существующему файлу — обрабатываем его
            for out_line in core.iter_lines_without_chars(
                    candidate, state["chars"], state["words_only"]):
                sys.stdout.write(out_line)
            continue
        print(process_text(line, state["chars"], state["words_only"]))
    print("Выход.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="vonniespeaker",
        description="Удаляет гласные (или другой настраиваемый набор символов) "
                    "из русского текста. Файлы .txt/.md, буфер обмена, stdin.",
    )
    p.add_argument("-V", "--version", action="version",
                   version=f"vonniespeaker {__version__}")
    p.add_argument("input", nargs="?",
                   help="Входной файл (.txt/.md). Без аргумента — интерактивный режим.")
    p.add_argument("-o", "--output", help="Куда записать результат (по умолчанию stdout)")
    p.add_argument("--inplace", action="store_true",
                   help="Перезаписать исходный файл результатом")
    p.add_argument("--chars", metavar="SET",
                   help="Набор удаляемых символов, напр. --chars 'аеёиоуыэюя' "
                        "или пресет 'vowels'/'digits'. По умолчанию — гласные.")
    p.add_argument("--words-only", action="store_true",
                   help="Удалять символы только внутри слов (буквы/цифры/_)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("-c", "--clipboard", action="store_true",
                      help="Взять текст из буфера обмена")
    mode.add_argument("-i", "--interactive", action="store_true",
                      help="Интерактивный REPL-режим (по умолчанию)")
    mode.add_argument("-s", "--stdin", action="store_true",
                      help="Читать текст из stdin (для конвейеров)")
    p.add_argument("--copy", action="store_true",
                   help="С --clipboard: записать результат обратно в буфер обмена")
    p.add_argument("--config", help="Путь к JSON-конфигу")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    cfg = load_config()
    if args.config:
        try:
            with open(args.config, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            if isinstance(user_cfg, dict):
                merged = dict(cfg)
                merged.update(user_cfg)
                cfg = merged
        except Exception as exc:
            print(f"[!] Не удалось прочитать конфиг {args.config}: {exc}",
                  file=sys.stderr)
            return 1

    chars = resolve_chars(args.chars, cfg, mode="presets")
    if not chars:
        print("[!] Пустой набор символов — нечего удалять.", file=sys.stderr)
        return 1

    if args.clipboard:
        return cmd_clipboard(args, chars)
    if args.stdin:
        return cmd_stdin(args, chars)
    if args.interactive:
        return cmd_interactive(args, chars)
    if args.input:
        if os.path.splitext(args.input)[1].lower() not in (".txt", ".md", ""):
            print(f"[!] Предупреждение: расширение не .txt/.md — обработаю как текст.",
                  file=sys.stderr)
        return cmd_file(args, chars)
    if not sys.stdin.isatty() and not args.interactive:
        # конвейер без явных аргументов — обработать stdin как поток
        return cmd_stdin(args, chars)
    return cmd_interactive(args, chars)


if __name__ == "__main__":
    raise SystemExit(main())
