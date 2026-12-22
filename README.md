# vonniespeaker

Консольная утилита на Python: удаляет гласные буквы (или любой настраиваемый
набор символов) из текста на русском языке. 
Работает на Windows, Linux и MacOS.

## Возможности

- **Интерактивный REPL-режим** — каждая введённая строка сразу обрабатывается
  и результат печатается в консоль
- Обработка файлов `.txt` и `.md` (потоково, безопасно для больших файлов,
  автоопределение кодировки: UTF-8 / UTF-16 / CP1251)
- Текст из буфера обмена (`-c`, `--copy` — вернуть результат в буфер)
- Чтение из `stdin` для конвейеров (`-s` или просто `... | vonniespeaker`)
- Редактирование файлов на месте (`--inplace`, `!file edit`)
- Настраиваемый набор удаляемых символов (`--chars`, `config.json`, `!chars`)
- Режим «только слова» — символы удаляются внутри слов, не трогая остальное
- ASCII-баннер при запуске (`!banner` — показать повторно)
- Команды в интерактивном режиме с префиксом `!`

## Установка

### Вариант 1: готовый exe (Windows)

Самый простой способ — скачать готовую сборку со страницы
**Releases** этого репозитория:

1. Откройте [Releases](../../releases) → последний релиз
2. Скачайте `vonniespeaker.exe` (Windows x64, ~12 МБ, Python не требуется)
3. Запустите его двойным кликом или из командной строки:

```powershell
.\vonniespeaker.exe            # интерактивный режим
.\vonniespeaker.exe file.txt   # обработать файл
```

> Windows SmartScreen может показать предупреждение при первом запуске
> (exe не подписан сертификатом) — нажмите «Подробнее → Выполнить в любом
> случае». Это нормально для самособранных утилит.

### Вариант 2: запуск из исходного кода (Windows / Linux / macOS)

Нужен только Python 3.8+, внешних зависимостей нет:

```bash
git clone https://github.com/<logicmental>/vonniespeaker.git
cd vonniespeaker
python -m vonniespeaker --help    # проверка
python -m vonniespeaker           # интерактивный режим
```

## Использование

### Интерактивный режим (по умолчанию)

```bash
python -m vonniespeaker
# или
vonniespeaker.exe
```

Каждая введённая строка обрабатывается сразу. Если ввести путь к
существующему файлу `.txt`/`.md` — он будет обработан автоматически.

Команды (вводятся с символа `!`, список — `!help`):

```
!help              список всех команд
!exit, !quit       выход
!banner            показать ASCII-баннер
!chars [набор]     показать/задать удаляемые символы
                   примеры: !chars аеиоуыэюя   !chars digits   !chars "абв123"
!words [on|off]    режим "только слова"
!clip [copy]       обработать буфер обмена; copy — вернуть результат в буфер
!file <путь>       обработать файл и вывести результат
!file edit <путь>  отредактировать файл на месте
!clear             очистить экран
!version           версия
```

### Файлы

```bash
# Из файла — результат в stdout
python -m vonniespeaker story.txt
python -m vonniespeaker story.md

# Из файла в новый файл
python -m vonniespeaker story.txt -o story_v.txt

# Перезаписать исходный файл
python -m vonniespeaker story.txt --inplace
```

### Буфер обмена

```bash
# Вывести обработанный текст из буфера
python -m vonniespeaker -c

# Обработать и вернуть результат обратно в буфер
python -m vonniespeaker -c --copy
```

### stdin / конвейеры

```bash
# Unix/Linux
cat story.txt | python -m vonniespeaker
cat story.txt | python -m vonniespeaker -s

# Windows PowerShell
Get-Content story.txt -Raw | python -m vonniespeaker
Get-Content story.txt -Raw | .\vonniespeaker.exe -s
```

### Свой набор символов

```bash
python -m vonniespeaker story.txt --chars "аеёиоуыэюя"
python -m vonniespeaker story.txt --chars digits      # пресеты: vowels, digits
```

### Только слова

```bash
python -m vonniespeaker story.txt --words-only
```

## Конфиг

Положите `vonniespeaker.json` (или `config.json`) рядом с запуском:

```json
{
  "chars": "аеёиоуыэюяАЕЁИОУЫЭЮЯ"
}
```

`--chars` в командной строке имеет приоритет над конфигом.

## Сборка из исходного кода

### Зависимости для сборки

```bash
pip install pyinstaller
```

### Сборка exe для Windows

Из корня репозитория:

```powershell
python -m PyInstaller --onefile --name vonniespeaker --icon icon.ico `
    --add-data "vonniespeaker\banner.txt;vonniespeaker" `
    --clean run_vonniespeaker.py
```

Результат: `dist\vonniespeaker.exe`.

> Если `vonniespeaker.exe` запущен — закройте его перед пересборкой
> (Windows блокирует перезапись занятого файла).

### Сборка под Linux

```bash
pyinstaller --onefile --name vonniespeaker \
    --add-data "vonniespeaker/banner.txt:vonniespeaker" \
    --clean run_vonniespeaker.py
```

(разделитель в `--add-data` на Linux — `:`, на Windows — `;`)

### Файлы проекта

```
├── vonniespeaker/           пакет с кодом
│   ├── __main__.py          точка входа (python -m vonniespeaker)
│   ├── cli.py               консольный интерфейс и REPL-команды
│   ├── core.py              удаление символов, кодировки
│   ├── clipboard.py         буфер обмена
│   ├── banner.py            загрузка ASCII-баннера
│   └── banner.txt           ASCII-баннер
├── run_vonniespeaker.py     точка входа для PyInstaller
├── icon.ico                 иконка приложения
├── config.json              пример конфига
├── vonniespeaker.spec       конфиг PyInstaller
└── README.md
```

## Зависимости

Внешних зависимостей для работы нет. Буфер обмена использует системные
утилиты: `powershell`/`clip` на Windows, `wl-paste`/`xclip`/`xsel` на Linux,
с fallback на tkinter.

## Лицензия

MIT
