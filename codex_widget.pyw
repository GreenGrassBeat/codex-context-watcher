import json, os, sqlite3, subprocess, sys, time
import base64
import binascii
import ctypes
from ctypes import wintypes
import hashlib
import re
import struct
import zlib
import tkinter as tk
import webbrowser
from math import hypot
from operator import itemgetter
from queue import Empty, Queue
from threading import Thread
from urllib.request import Request, urlopen
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from tempfile import NamedTemporaryFile
from tkinter import colorchooser, filedialog, font as tkfont, messagebox, simpledialog, ttk
from pathlib import Path

try:
    import winreg
except ImportError:
    winreg = None

CODEX_DIR = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
SESSIONS_DIR = CODEX_DIR / "sessions"
ARCHIVED_SESSIONS_DIR = CODEX_DIR / "archived_sessions"
DESKTOP_STATE_PATH = CODEX_DIR / ".codex-global-state.sqlite"
INDEX_PATH = CODEX_DIR / "session_index.jsonl"
GLOBAL_STATE_PATH = CODEX_DIR / ".codex-global-state.json"
CFG_PATH = CODEX_DIR / "widget_settings.json"
NOTIFICATIONS_PATH = CODEX_DIR / "widget_notifications.json"
NOTES_PATH = CODEX_DIR / "widget_notes.sqlite"
POLL_MS = 2500
DESKTOP_POLL_MS = 400
ACTIVE_SECONDS = 3600
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "CodexContextWidget"
APP_VERSION = (1, 3, 0)
# The 16 and 32 px frames of assets/CodexContextWatcher.ico keep the script standalone.
APP_ICONS = (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAAAJcEhZcwAA"
    "DsMAAA7DAcdvqGQAAAKcSURBVDhPbdPdS1NxHMfx359g5eYedHMzy4dt7nnn7PnB6XRuZ3PNFNGsiWi1YYWZ4AOYKBapBDYS"
    "o4QkLSIwSS+6zLqQWLddeV0IXnr5ifM7niHpxbl88ft+37/fIYQQoua4Ek17y6I2ESlo4k2ojIVR2dYIdWsI6pYgVM1+qJp8"
    "qGj0oDzoLigD7Gu5j63hLVGnW2XaZMuBNhGBiNVRAasiAYorwt4T7IIy4ITCz0DutR8rnDYj0SQjeS3XLOA2AdszMWTXBrCw"
    "N4Jn30YwtZ1FMBsvYoXPAbnHBrnLskM08aaDSooboY6GkMnfQv7XGDLLfQgNJxDKceAm0pjezaEq6obCaxcxyljTMTm97+Bq"
    "Px5+uI2qaICOXR5yQ8mP7Weh8DEUp3KDGH06C5nTjDLGCCJi5yCH5/ujAub35XHAeYIdwsluK1Y21/Hn8JBiqd0AIsbiT+56"
    "0k3xwtor3JufOYP5sWWsqYilNj2IWPpFYQxsf7RYenNnG8Nz08K+bisdmWJHA2pjLCRWPSQWHQi937AXb35PwNAZhjLA0tI8"
    "3vjy+QxWukz4+PcxxaWmOhAx1uT2XXDjKRqriF0WrGysY+/nPl6+ewupzQBHjx9L3+9TXNpQAyLGio4mMb2bpfvar8WEfZ1m"
    "hHquIzGUQbA7DYlVh+xqL7pmUhRfMlwFOV16cusOUlPt58biR/bcDGKRP53H+iu4qKsGkfuZI/FlaZtZzH3N4dH7AbA3gkVs"
    "7vBgKN9NscqlL+ILdVUgCq/j0/+lk+Mcln48wNbRLP2W90fQO5+mI1Ncf5nikhpNgUhddkbcV8YYaWk+lnhNNJax9jwMbUe8"
    "k/6RMsYUKWOMBSnFehpLYq4vlqZYVy3gWi2PD6rTsT7e/gM5PrtMstBhfQAAAABJRU5ErkJggg==",
    "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAAAJcEhZcwAA"
    "DsMAAA7DAcdvqGQAAAVzSURBVFhHnZdrTJtVGMffj36EOaDAoLQUKBu3lhZaSu+0tNzachPKbcAElA0LA8oQHMp1c4wB21ww"
    "2aYsGX4YRLNIzKJsych0U2dizKImYqKJyb4Q9QPu02POad/T91ZgvMk/adq35/dc/uc5ORTFecSVZfJkj3NM4nGsSd2OLamr"
    "GCRIFXZIKrdBUhlSEYhLi0BcYgWx04KV6DBDYrEJEu1GrASbARKK9HDEWrgVb9Gtx5t1Y/FGnYbLI4+4xfhKcpVzWupxApbb"
    "EQITeBBcaiVwDA4DT7AWogDgiEUH8eYCiDdrId6kvSE2GiN4cGml8ykNPigcg0OZB8A03KSFOJMmIEPeVpRRLSIBJFeWzAnC"
    "EZgJR+Ag3HDSDdbeyoB8nv3BjUj5KAAQ6VVrGC7zODQEzu03Ay5z2cA72wwT93rhs+0pQd38ZRTaFlsgpdwYLDkTnk/gsXo1"
    "Vlyhqo6SeJzTgnCG2Yw9Hvjwp7d5wHC683wCqsdrw8MLVVginfI2JXE71vn9DsBlbjv0fNzJAyAtPPbD7MMBmH3YD1efDvF+"
    "RyJwQx4brsvFiilQPKMkFcXbQmaTuW3wwQ/DrAU/+fM98J5vgFS3hd1vayEue910Hdz4eQS/O/2Vb1e4qEAJIq0CKKF+I6Nx"
    "M5+53wcZNfaXNhsCZ7scUNbZGgIH4SJNDlBCcNRzJrxlvoW9v5lwntn4cPpZf7BB4DGaHIjJzwaKO9lkFUUsw6HM9w/nm803"
    "OUYC+O/FCxY8OhAAe6y2LBxn9Zwuu7LWBRc/ug7FHa3cyRYWjpRk1sKvv29h+OTVhRA8LwuL4k62i5sDJABkODrzK7eXSRYN"
    "/j4+fA+zoX5z4dHqTKCY8LRKG4GjvSwtMZGSN/r7WKVsGEQuPyBcHYBHqVAAjJPM0O0iAcw/HuQ5vffcBDuIgbdYk42GM51O"
    "g1McGsiuKiRgrNwMoMhhUmwCz9hrJICzd08Jms03M84KArmc7vdu8DvPx/G6+vYiiFJlYHiU8hhQzGO0/nwDCWB4tZsHR/22"
    "tTfB3//+Q4IoavWy4ajkTKfnZYF3uoas2z5fT+CHFUeBYp7hxf2V5MWZjV6e07nwC9eX+P3mwJHeuNYYMvZUNYEfzkkHijnZ"
    "VE0O8uKtrXdYcENTrSC86+wZ2Pz+W9j87gnR4LkJltmm7p0i65aeLiHwUAAMs9GzHEnX4SROX7x1kwdXV5WR77iPs7URw8Um"
    "Jek/UqI+OwDPlmNR3MnmWz5BXp7/ZoBss6qeLpzp5LXLLLOt3P2UlT3S5/e/hCMFKmw2/8rrZL33N3ws+KtZaUBxnZ7bYMMz"
    "gP5T63wja7Lt1e/QNssAc5edrINkP2knYKzMVKCExiqC0n9CwaibrS8Hz80AsVEBy7+NknVGVjtC8MxUrEMZKUBx4XTJUfmZ"
    "QRyf8+5rsiE4ypwJR5+TzQoe/NAxGVBxJs2O0DGqqLOwWoF06et+yKnWh4WjrP0rIQ/RcvlLQ3AEDsIjjyYDFWvSPOLC6Z7r"
    "2myw9OMZ3oIXHvTCiUUveKerwT1cAe0L9TCy1slyO9LKH+/uCo+QS/+i4gz5c0LHKN3vBKMK3lxq5gWxl6a+6AapKYfACTgI"
    "j0yXQqRcskbFGfPrwsGZZtO2WFgDJZyuPBmAkl4Hy+lC8Ai5BCLl4iF8N4jVqzf2dYzmZUGSWQml/aV4pp9eboOR1U5ov1QH"
    "1aMVkGxWCjqdLjkTHpGW9AzdyHAA6JokKsjd3hXOcTqa58yZzhwu+4DvpNS4csjVDFdBmysXaRWPWPv7oHCO2XC/GZnLasvD"
    "35KjNYqu6Lysjej8rG3uZGMeo0w4s99C8Ih06U6EXLIRmSoeImUPPv8DFrWFLAq4ZNIAAAAASUVORK5CYII=",
)
GITHUB_ICON = (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAAAJcEhZcwAA"
    "DsMAAA7DAcdvqGQAAAD8SURBVDhPlZOrjoJBDEaPRCKRSCQSieQRkEjkypU4JBLJIyCRSB4DiUQid3OaKRkmP7cvaebSfp3e"
    "Bl5jDEzL+jFGwB7465ADMGkJNRbArYPYyhroteQlcAaOwLWDpOhcvXbbmmzYKlfl3AfmJX/3rp4HRa+dDr0P6NWLTV68wU+x"
    "N5LIxcMFmLWWTyBHe3lRVTe71uoNLGQ4sHhubN038MFwYNhurPw3yLpFlbNNFucTOC/JCVjN7LPteoV62FwDpmFO2V8dtiPr"
    "rORDKb+1gQ688OPoKIcmke1OOTX6qIWfxRHVwX3KCoygJg8b/R3maEdyrBOmac4PYf8DbWRWkOm59cIAAAAASUVORK5CYII="
)
RESIZE_CURSORS = {
    "n": "size_ns", "s": "size_ns", "w": "size_we", "e": "size_we",
    "nw": "size_nw_se", "se": "size_nw_se", "ne": "size_ne_sw", "sw": "size_ne_sw",
}
REPOSITORY = "GreenGrassBeat/codex-context-watcher"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"
LATEST_RELEASE_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
RELEASE_ASSET = "CodexContextWatcher.exe" if getattr(sys, "frozen", False) else "codex_widget.pyw"

CORNER_KEY = "#010002"
CARD_INSET = 7
PALETTES = {
    "Закат": {
        "gradient_start": "#b34c78", "gradient_end": "#286b92", "bg_color": "#25203a",
        "text_color": "#f8f3fc", "muted_color": "#ccc0d9", "control_color": "#433856",
        "track_color": "#45374f", "accent_color": "#8ccdef", "warn_color": "#ff9d96",
    },
    "Полночь": {
        "gradient_start": "#364787", "gradient_end": "#2b9b9b", "bg_color": "#182538",
        "text_color": "#f2f7ff", "muted_color": "#aabae1", "control_color": "#293b5a",
        "track_color": "#304260", "accent_color": "#87e8d2", "warn_color": "#ffad89",
    },
    "Графит": {
        "gradient_start": "#464650", "gradient_end": "#26262d", "bg_color": "#202025",
        "text_color": "#fafafa", "muted_color": "#bcbcc6", "control_color": "#35353d",
        "track_color": "#383842", "accent_color": "#a7e4ba", "warn_color": "#ff9a9a",
    },
    "Хвоя": {
        "gradient_start": "#1d544f", "gradient_end": "#8f9e52", "bg_color": "#172b24",
        "text_color": "#f0f8e9", "muted_color": "#bfceb2", "control_color": "#29443a",
        "track_color": "#395247", "accent_color": "#aae587", "warn_color": "#ffbc8f",
    },
    "Лаванда": {
        "gradient_start": "#5662a7", "gradient_end": "#c18ab8", "bg_color": "#25243d",
        "text_color": "#f6f1ff", "muted_color": "#d2c7ee", "control_color": "#42395b",
        "track_color": "#49456a", "accent_color": "#cbb9ff", "warn_color": "#ff9fac",
    },
    "Медь": {
        "gradient_start": "#cb6b3e", "gradient_end": "#744947", "bg_color": "#33241f",
        "text_color": "#fff3e7", "muted_color": "#dfbfad", "control_color": "#523528",
        "track_color": "#624d42", "accent_color": "#f5b879", "warn_color": "#ff8e86",
    },
    "Океан": {
        "gradient_start": "#114765", "gradient_end": "#369a87", "bg_color": "#102c36",
        "text_color": "#edfaff", "muted_color": "#b2d3db", "control_color": "#224552",
        "track_color": "#345867", "accent_color": "#76e5de", "warn_color": "#ffc097",
    },
    "Слива": {
        "gradient_start": "#604086", "gradient_end": "#b34c62", "bg_color": "#2d203a",
        "text_color": "#fff0fa", "muted_color": "#ddc2dd", "control_color": "#49334f",
        "track_color": "#593d66", "accent_color": "#eba6de", "warn_color": "#ffb5a3",
    },
    "Арктика": {
        "gradient_start": "#9ccbdd", "gradient_end": "#7290b7", "bg_color": "#e9f4f9",
        "text_color": "#182f47", "muted_color": "#47617a", "control_color": "#d0e4ef",
        "track_color": "#c0d5e4", "accent_color": "#257b9b", "warn_color": "#a63d38",
    },
    "Песок": {
        "gradient_start": "#c29963", "gradient_end": "#ac785b", "bg_color": "#f4ead9",
        "text_color": "#3e2a26", "muted_color": "#664e44", "control_color": "#ead7be",
        "track_color": "#dbc4a8", "accent_color": "#5a7560", "warn_color": "#a0343c",
    },
}

LANGUAGES = {"en": "English", "ru": "Russian"}
ENGLISH = {
    'Версия {version}': 'Version {version}',
    'Проверить обновления': 'Check for updates',
    'Проверяем GitHub…': 'Checking GitHub…',
    'Обновлений нет.': 'No updates available.',
    'Доступна версия {version}.': 'Version {version} is available.',
    'Не удалось проверить обновления. Попробуйте ещё раз.': 'Could not check for updates. Try again.',
    'Скачать {filename}': 'Download {filename}',
    'Открыть релиз': 'Open release',
    'Закат': 'Sunset',
    'Полночь': 'Midnight',
    'Графит': 'Graphite',
    'Хвоя': 'Pine',
    'Лаванда': 'Lavender',
    'Медь': 'Copper',
    'Океан': 'Ocean',
    'Слива': 'Plum',
    'Арктика': 'Arctic',
    'Песок': 'Sand',
    'Без проекта': 'No project',
    'Цвета темы должны быть записаны в формате #RRGGBB.': 'Theme colors must use the #RRGGBB format.',
    'В теме некорректно указано название шрифта.': 'The theme contains an invalid font name.',
    'В теме некорректно указано значение {key}.': 'The theme contains an invalid value for {key}.',
    'Не удалось открыть картинку. Выберите доступный файл PNG, JPEG, BMP, GIF или TIFF.': 'Could not open the image. Choose a readable PNG, JPEG, BMP, GIF, or TIFF file.',
    'Файл темы превышает 12 МиБ.': 'The theme file is larger than 12 MiB.',
    'Выберите JSON-файл темы виджета версии 1.': 'Choose a version 1 widget theme JSON file.',
    'Фоновая картинка в JSON повреждена.': 'The background image in the JSON file is invalid.',
    'Заметки по чату': 'Chat notes',
    'Не удалось сохранить заметку. Попробуйте закрыть виджет ещё раз.': 'Could not save your note. Try closing the widget again.',
    ' · не удалось загрузить': ' · could not load',
    ' · не удалось сохранить': ' · could not save',
    'Файл фоновой картинки недоступен.': 'The background image file is unavailable.',
    'Ожидание сессии…': 'Waiting for a session…',
    'Открытый чат Codex': 'Open Codex chat',
    'Ожидание локального журнала': 'Waiting for the local session log',
    'Чат ChatGPT': 'ChatGPT chat',
    'Нет открытого чата Codex': 'No Codex chat is open',
    'Локальный счётчик недоступен': 'Local context count unavailable',
    'Нет замера контекста': 'No context measurement',
    '{count} токенов': '{count} tokens',
    'Порог появится после определения окна': 'Waiting for the model’s context limit',
    'Порог перехода': 'Context threshold',
    'Вернуть порог по умолчанию': 'Restore default threshold',
    'Не удалось сохранить порог': 'Could not save threshold',
    'Порог перехода {count}': 'Context threshold: {count}',
    'До перехода {count}': '{count} until threshold',
    'Порог превышен на {count}': '{count} over threshold',
    'Достигнут порог перехода': 'Threshold reached',
    'Последний ход {change}': 'Last turn {change}',
    'Сжатие {time:%d.%m %H:%M}': 'Compacted {time:%d %b %H:%M}',
    'Контекст сжат': 'Context compacted',
    'Настройки виджета Codex': 'Codex Widget Settings',
    'Общие': 'General',
    'Оформление': 'Appearance',
    'Фон': 'Background',
    'Темы': 'Themes',
    'Токены': 'Tokens',
    'Проценты окна': '% of context window',
    'Все недавние чаты': 'All recent chats',
    'Открытый чат': 'Open chat',
    'Единицы порога': 'Threshold units',
    'Повтор через сколько токенов': 'Repeat interval (tokens)',
    'Уведомления для': 'Notify for',
    'Поверх всех окон': 'Always on top',
    'Показывать имя текущего чата': 'Show the current chat title',
    'Запускать при старте Windows': 'Start with Windows',
    'Сворачивать в трей при закрытии': 'Minimize to tray on close',
    'Показать виджет': 'Show widget',
    'Выход': 'Exit',
    'Язык интерфейса': 'Interface language',
    'Настройки': 'Settings',
    'Введите положительные целые числа. Процент порога должен быть от 1 до 100.': 'Enter positive whole numbers. The percentage threshold must be between 1 and 100.',
    'Отмена': 'Cancel',
    'Сохранить': 'Save',
    'Начало градиента': 'Gradient start',
    'Конец градиента': 'Gradient end',
    'Фон карточки': 'Card background',
    'Кнопки': 'Buttons',
    'Основной текст': 'Primary text',
    'Вторичный текст': 'Secondary text',
    'Дорожка шкалы': 'Meter track',
    'Заполнение': 'Meter fill',
    'Предупреждение': 'Warning',
    'Своя палитра': 'Custom palette',
    'Размер шрифта должен быть от 8 до 18 пт.': 'Font size must be between 8 and 18 pt.',
    'Палитра': 'Palette',
    'Шрифт': 'Font',
    'Размер, пт': 'Size (pt)',
    'Радиус углов': 'Corner radius',
    'Непрозрачность окна': 'Window opacity',
    'Непрозрачность карточки': 'Card opacity',
    'Матовое стекло': 'Frosted glass',
    'Непрозрачность градиента или картинки': 'Gradient or image opacity',
    'Масштаб': 'Zoom',
    'Сдвиг по горизонтали': 'Horizontal offset',
    'Сдвиг по вертикали': 'Vertical offset',
    'Размытие': 'Blur',
    'Затемнение картинки': 'Image dimming',
    'Градиент': 'Gradient',
    'Картинка из файла темы': 'Image from theme',
    '{name} · файл отсутствует': '{name} · file missing',
    'Фон виджета': 'Widget background',
    'Выберите картинку для фона': 'Choose a background image',
    'Картинки': 'Images',
    'Выбрать картинку…': 'Choose image…',
    'Вернуть градиент': 'Restore gradient',
    'Сбросить кадрирование': 'Reset framing',
    'Сохранить палитру': 'Save Palette',
    'Название палитры': 'Palette name',
    'Выберите свободное название длиной до 60 символов.': 'Choose an available name with up to 60 characters.',
    'Обновить палитру «{name}»?': 'Update the “{name}” palette?',
    'Экспорт темы': 'Export Theme',
    'Тема JSON': 'JSON theme',
    'Тема сохранена в {name}.': 'Theme saved to {name}.',
    'Импорт темы': 'Import Theme',
    'Тема загружена в предпросмотр. Нажмите «Сохранить», чтобы применить её.': 'Theme preview loaded. Select Save to apply it.',
    'Экспортировать тему в JSON…': 'Export theme as JSON…',
    'Импортировать тему из JSON…': 'Import theme from JSON…',
    'Codex: пора в новый чат': 'Codex: time for a new chat',
}


def translate(text: str, language: str) -> str:
    return ENGLISH.get(text, text) if language == "en" else text


DEFAULT_CFG = {
    "language": "ru",
    **PALETTES["Закат"],
    "corner_radius": 18,
    "background_image": "",
    "image_dimming": 0.45,
    "image_zoom": 1.0,
    "image_x": 0.5,
    "image_y": 0.5,
    "image_blur": 0,
    "card_blur": 0,
    "glass_tint": 0.40,
    "card_opacity": 1.0,
    "custom_palettes": {},
    "palette_name": "",
    "width": None,
    "height": None,
    "font_family": "Segoe UI",
    "font_size": 10,
    "limit": 240000,
    "limit_mode": "tokens",
    "limit_percent": 50,
    "notification_scope": "recent",
    "repeat_step": 50000,
    "alpha": 0.90,
    "topmost": True,
    "close_to_tray": False,
    "show_chat_name": True,
    "x": 1200,
    "y": 40,
}


THEME_KEYS = (*PALETTES["Закат"], "corner_radius", "font_family", "font_size",
              "alpha", "image_dimming", "image_zoom", "image_x", "image_y", "image_blur", "card_blur", "glass_tint", "card_opacity")
THEME_FORMAT = "codex-context-widget-theme"
THEME_FILE_LIMIT = 12 * 1024 * 1024


@dataclass(frozen=True)
class GitHubRelease:
    tag: str
    version: tuple[int, int, int]
    download_url: str | None

    @property
    def page_url(self) -> str:
        return f"{REPOSITORY_URL}/releases/tag/{self.tag}"


def fetch_latest_release() -> GitHubRelease:
    request = Request(LATEST_RELEASE_URL, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "CodexContextWatcher",
    })
    with urlopen(request, timeout=8) as response:
        payload = json_object(json.load(response))

    tag = payload.get("tag_name")
    version = re.fullmatch(r"v?([0-9]{1,6})\.([0-9]{1,6})\.([0-9]{1,6})", tag or "") if isinstance(tag, str) else None
    if version is None:
        raise ValueError("Invalid GitHub release tag")

    expected = f"{REPOSITORY_URL}/releases/download/{tag}/{RELEASE_ASSET}"
    assets = payload.get("assets")
    has_download = isinstance(assets, list) and any(
        isinstance(asset, dict) and asset.get("name") == RELEASE_ASSET
        and asset.get("browser_download_url") == expected for asset in assets
    )
    return GitHubRelease(tag, tuple(map(int, version.groups())), expected if has_download else None)


def theme_values(data: dict, language: str = "ru") -> dict:
    theme = {key: data.get(key, DEFAULT_CFG[key]) for key in THEME_KEYS}
    if not all(isinstance(theme[key], str) and re.fullmatch(r"#[a-fA-F0-9]{6}", theme[key])
               for key in PALETTES["Закат"]):
        raise ValueError("Цвета темы должны быть записаны в формате #RRGGBB.")
    if not isinstance(theme["font_family"], str) or not 1 <= len(theme["font_family"].strip()) <= 120:
        raise ValueError("В теме некорректно указано название шрифта.")
    for key, low, high in (
        ("corner_radius", 0, 32), ("font_size", 8, 18),
        ("alpha", 0.25, 1), ("image_dimming", 0, 1), ("card_opacity", 0, 1), ("glass_tint", 0, 1),
        ("image_zoom", 1, 3), ("image_x", 0, 1), ("image_y", 0, 1), ("image_blur", 0, 24), ("card_blur", 0, 32),
    ):
        value = theme[key]
        numeric_types = (int,) if key in ("corner_radius", "font_size", "image_blur", "card_blur") else (int, float)
        if type(value) not in numeric_types or not low <= value <= high:
            message = translate("В теме некорректно указано значение {key}.", language)
            raise ValueError(message.format(key=key))
    return theme


def norm_path(p: str) -> str:
    if not p:
        return ""
    s = p.strip()
    if s.startswith("\\\\?\\"):
        s = s[4:]
    return os.path.normcase(os.path.normpath(s))


def is_autostart_enabled() -> bool:
    if not winreg:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, APP_REG_NAME)
            return True
    except OSError:
        return False


def set_autostart(enable: bool) -> None:
    if not winreg:
        return
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                exe = Path(sys.executable)
                pythonw = exe.with_name("pythonw.exe")
                runner = str(pythonw if pythonw.exists() else exe)
                script = str(Path(__file__).resolve())
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, f'"{runner}" "{script}"')
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def json_object(value) -> dict:
    return value if isinstance(value, dict) else {}


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return json_object(value)


def load_cfg() -> dict:
    saved = read_json(CFG_PATH)
    if "gradient_start" not in saved:
        # Keep custom colors from the earlier flat theme.
        for key, old_default in (
            ("bg_color", "#18181b"), ("accent_color", "#22c55e"), ("warn_color", "#ef4444"),
        ):
            if saved.get(key) == old_default:
                saved.pop(key)
    cfg = DEFAULT_CFG | saved
    cfg["chat_limits"] = {}
    for key, policy in json_object(saved.get("chat_limits")).items():
        mode = json_object(policy).get("limit_mode")
        if mode not in ("tokens", "percent"):
            continue
        value = policy.get("limit_percent" if mode == "percent" else "limit")
        if type(value) is int and value > 0 and (mode != "percent" or value <= 100):
            cfg["chat_limits"][key] = policy
    if not isinstance(cfg["language"], str) or cfg["language"] not in LANGUAGES:
        cfg["language"] = DEFAULT_CFG["language"]
    return cfg


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
            temporary = Path(f.name)
            json.dump(data, f, indent=2, ensure_ascii=False)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def save_cfg(cfg: dict) -> None:
    write_json(CFG_PATH, cfg)


def send_toast(title: str, body: str) -> None:
    t_esc = title.replace("'", "''")
    b_esc = body.replace("'", "''")
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null; "
        "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1); "
        "$t = $x.GetElementsByTagName('text'); "
        f"$t.Item(0).AppendChild($x.CreateTextNode('{t_esc}')) > $null; "
        f"$t.Item(1).AppendChild($x.CreateTextNode('{b_esc}')) > $null; "
        "$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe'; "
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show($x)"
    )
    subprocess.Popen(
        ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def load_projects() -> tuple[dict[str, str], dict[str, str]]:
    data = read_json(GLOBAL_STATE_PATH)
    try:
        uri = DESKTOP_STATE_PATH.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=0.1)) as db:
            rows = db.execute(
                """SELECT key, value FROM settings WHERE scope = 'global'
                   AND key IN ('local-projects', 'thread-project-assignments', 'electron-workspace-root-labels')"""
            ).fetchall()
        for key, value in rows:
            try:
                data[key] = json.loads(value)
            except ValueError:
                continue
    except sqlite3.Error:
        pass
    labels = {}
    project_names = {}
    for project_id, record in json_object(data.get("local-projects")).items():
        project = json_object(record)
        name = project.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        name = name.strip()
        project_names[project.get("id") or project_id] = name
        roots = project.get("rootPaths")
        if isinstance(roots, list):
            for root in roots:
                if isinstance(root, str) and root.strip():
                    labels[norm_path(root)] = name

    legacy = data.get("electron-workspace-root-labels")
    if isinstance(legacy, str):
        try:
            legacy = json.loads(legacy)
        except ValueError:
            legacy = None
    if isinstance(legacy, dict):
        for root, name in legacy.items():
            if root and isinstance(name, str) and name.strip():
                labels.setdefault(norm_path(root), name.strip())

    assigned = {}
    for thread_id, record in json_object(data.get("thread-project-assignments")).items():
        membership = json_object(record)
        if membership.get("projectKind") == "local":
            name = project_names.get(membership.get("projectId"))
            if name:
                assigned[thread_id] = name
    return assigned, labels


def resolve_project_label(thread_id: str, cwd: str, projects: tuple[dict, dict], empty_label="Без проекта") -> str:
    assigned, labels = projects
    if thread_id in assigned:
        return assigned[thread_id]
    if not cwd:
        return empty_label
    ncwd = norm_path(cwd)
    matches = (
        root for root in labels
        if ncwd == root or ncwd.startswith(root.rstrip(os.sep) + os.sep)
    )
    root = max(matches, key=len, default=None)
    return labels[root] if root is not None else (Path(cwd).name or cwd)


def state_databases() -> list[Path]:
    return sorted(CODEX_DIR.glob("state_*.sqlite"), reverse=True)


def load_thread_names() -> dict[str, str]:
    names: dict[str, str] = {}
    if INDEX_PATH.exists():
        try:
            with INDEX_PATH.open(encoding="utf-8", errors="ignore") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    tid = rec.get("id")
                    tname = (rec.get("thread_name") or "").strip()
                    if tid and tname:
                        names[tid] = tname
        except OSError:
            pass

    for db_path in state_databases():
        try:
            uri = db_path.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=0.4)) as conn:
                for tid, title in conn.execute("SELECT id, title FROM threads WHERE title IS NOT NULL AND title != ''"):
                    if tid and tid not in names:
                        names[tid] = str(title).strip()
            break
        except Exception:
            continue
    return names


def shorten(text: str, size: int) -> str:
    return text if len(text) <= size else text[:size - 1] + "…"


def token_text(tokens: int, language: str = "ru") -> str:
    if tokens < 1000:
        return str(tokens)
    value = f"{tokens / 1000:.1f}".removesuffix(".0")
    return (value.replace(".", ",") if language == "ru" else value) + "k"


def file_stamp(path: Path) -> tuple | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def load_desktop_route(path: Path) -> str | None:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.1)) as db:
        owner = db.execute(
            "SELECT value FROM settings WHERE scope = 'global' AND key = 'electron-renderer-content-owner'"
        ).fetchone()
        owner = json.loads(owner[0]) if owner else None
        preferred = f"electron-owner-atoms:{owner}" if isinstance(owner, str) and owner else "electron-owner-atoms"
        row = db.execute(
            """SELECT value FROM settings
               WHERE key = 'desktop-last-route-v1' AND scope IN (?, 'electron-owner-atoms')
               ORDER BY scope = ? DESC LIMIT 1""",
            (preferred, preferred),
        ).fetchone()
    if row:
        value = json.loads(row[0])
        route = value.get("route") if isinstance(value, dict) else value
        if isinstance(route, str) and route.startswith("/"):
            return route
    return None


UUID_PATTERN = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
ROLLOUT_ID = re.compile(rf"(?:^|-)({UUID_PATTERN})(?:_{UUID_PATTERN})?$", re.I)
ROLLOUT_TIME = re.compile(r"^rollout-(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2})-")
LOCAL_ROUTE = re.compile(rf"^/local/({UUID_PATTERN})(?=$|[/#?])", re.I)


def local_thread_id(route: str | None) -> str | None:
    match = LOCAL_ROUTE.match(route or "")
    return match.group(1).lower() if match else None


def rollout_thread_id(path: Path) -> str:
    # Resumed chats append a segment UUID after the thread UUID.
    match = ROLLOUT_ID.search(path.stem)
    return match.group(1).lower() if match else ""


def rollout_order(path: Path, stamp: tuple) -> tuple:
    match = ROLLOUT_TIME.match(path.name)
    timestamp = match.group(1) if match else datetime.fromtimestamp(stamp[3] / 1e9).strftime("%Y-%m-%dT%H-%M-%S")
    return timestamp, stamp[3], path.name


@dataclass
class SessionLog:
    path: Path
    stamp: tuple | None = None
    offset: int = 0
    thread_id: str = ""
    cwd: str = ""
    first_prompt: str = ""
    tokens: int | None = None
    capacity: int | None = None
    turn_start: int | None = None
    turn_has_usage: bool = False
    turn_delta: int | None = None
    compacted_at: str = ""
    turn_context: tuple[str, str] | None = None

    @property
    def key(self) -> str:
        return self.thread_id or str(self.path)

    def __post_init__(self):
        if not self.thread_id:
            self.thread_id = rollout_thread_id(self.path)

    def title(self, names: dict) -> str:
        return " ".join((names.get(self.thread_id) or self.first_prompt or self.path.stem).split())

    def read_new_lines(self, stamp: tuple) -> None:
        # Keep the offset at the last complete line while Codex appends a record.
        with self.path.open("rb") as f:
            f.seek(self.offset)
            while self.offset < stamp[2] and (line := f.readline(stamp[2] - self.offset)):
                if not line.endswith(b"\n"):
                    break
                self.offset = f.tell()
                try:
                    record = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if isinstance(record, dict):
                    self.apply(record)
        self.stamp = stamp

    def apply(self, record: dict) -> None:
        kind = record.get("type")
        payload = record.get("payload")
        if not isinstance(payload, dict):
            return
        if kind == "session_meta":
            self.thread_id = payload.get("id") or self.thread_id
            self.cwd = self.cwd or payload.get("cwd") or ""
        elif kind == "turn_context":
            model, effort = payload.get("model"), payload.get("effort")
            self.turn_context = (
                model.strip() if isinstance(model, str) else "",
                effort.strip() if isinstance(effort, str) else "",
            )
        elif kind == "compacted":
            self.compacted_at = record.get("timestamp") or "unknown"
        elif kind == "event_msg":
            event = payload.get("type")
            if event == "token_count":
                self.apply_token_count(payload.get("info"))
            elif event == "task_started":
                self.turn_start = self.tokens
                self.turn_has_usage = False
            elif event in ("task_complete", "turn_aborted"):
                if event == "task_complete" and self.turn_has_usage and self.turn_start is not None:
                    self.turn_delta = self.tokens - self.turn_start
                elif event == "task_complete":
                    self.turn_delta = None
                self.turn_start = None
                self.turn_has_usage = False
            elif event == "context_compacted":
                self.compacted_at = record.get("timestamp") or "unknown"
            elif event == "user_message" and not self.first_prompt:
                self.remember_prompt(payload.get("message"))
        elif kind == "response_item" and not self.first_prompt:
            if payload.get("type") == "message" and payload.get("role") == "user":
                for part in payload.get("content") or []:
                    if isinstance(part, dict):
                        self.remember_prompt(part.get("text"))
                        if self.first_prompt:
                            break

    def remember_prompt(self, message) -> None:
        if isinstance(message, str):
            text = message.strip()
            if text and not text.startswith("<"):
                self.first_prompt = text.splitlines()[0]

    def apply_token_count(self, info) -> None:
        if not isinstance(info, dict):
            return
        capacity = info.get("model_context_window")
        if type(capacity) is int and capacity > 0:
            self.capacity = capacity
        last = info.get("last_token_usage")
        if not isinstance(last, dict):
            return
        tokens = last.get("total_tokens")
        if type(tokens) is not int:
            input_tokens = last.get("input_tokens")
            output_tokens = last.get("output_tokens")
            if type(input_tokens) is int and type(output_tokens) is int:
                tokens = input_tokens + output_tokens
        if type(tokens) is int and tokens >= 0:
            self.tokens = tokens
            self.turn_has_usage = True


def notification_limit(cfg: dict, capacity: int | None) -> int | None:
    if cfg["limit_mode"] == "percent":
        return (capacity * cfg["limit_percent"] + 99) // 100 if capacity else None
    return cfg["limit"]


def read_chat_note(thread_id: str) -> str:
    if not NOTES_PATH.exists():
        return ""
    with closing(sqlite3.connect(NOTES_PATH.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.2)) as db:
        row = db.execute("SELECT text FROM notes WHERE thread_id = ?", (thread_id,)).fetchone()
    return row[0] if row else ""


def save_chat_notes(pending: dict[str, str]):
    with closing(sqlite3.connect(NOTES_PATH, timeout=0.2)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS notes (thread_id TEXT PRIMARY KEY, text TEXT NOT NULL)")
        for thread_id, text in pending.items():
            if text:
                db.execute(
                    "INSERT INTO notes VALUES (?, ?) ON CONFLICT(thread_id) DO UPDATE SET text = excluded.text",
                    (thread_id, text),
                )
            else:
                db.execute("DELETE FROM notes WHERE thread_id = ?", (thread_id,))


def corner_distance(x: int, y: int, width: int, height: int, radius: int) -> float:
    return hypot(max(radius - x, x - (width - 1 - radius), 0),
                 max(radius - y, y - (height - 1 - radius), 0))


@dataclass(frozen=True)
class BackgroundImage:
    width: int
    height: int
    rgb: bytes

    def cover_samples(
        self, width: int, height: int, zoom: float = 1.0, x: float = 0.5, y: float = 0.5,
    ) -> tuple[list[int], list[int]]:
        scale = max(width / self.width, height / self.height) * zoom
        left = (self.width - width / scale) * x
        top = (self.height - height / scale) * y
        columns = [3 * min(self.width - 1, int(left + (column + 0.5) / scale)) for column in range(width)]
        rows = [3 * self.width * min(self.height - 1, int(top + (row + 0.5) / scale)) for row in range(height)]
        return columns, rows


def blur_pass(pixels: bytes, lines: int, length: int, stride: int, step: int, radius: int) -> bytes:
    output = bytearray(len(pixels))
    window = radius * 2 + 1
    last = length - 1
    for line in range(lines):
        start = line * stride
        red = green = blue = 0
        for position in range(-radius, radius + 1):
            index = start + min(last, max(0, position)) * step
            red += pixels[index]
            green += pixels[index + 1]
            blue += pixels[index + 2]
        for position in range(length):
            index = start + position * step
            output[index] = (red + radius) // window
            output[index + 1] = (green + radius) // window
            output[index + 2] = (blue + radius) // window
            outgoing = start + max(0, position - radius) * step
            incoming = start + min(last, position + radius + 1) * step
            red += pixels[incoming] - pixels[outgoing]
            green += pixels[incoming + 1] - pixels[outgoing + 1]
            blue += pixels[incoming + 2] - pixels[outgoing + 2]
    return bytes(output)


def blur_rgb(pixels: bytes, width: int, height: int, radius: int) -> bytes:
    stride = width * 3
    for _ in range(2):
        pixels = blur_pass(pixels, height, width, stride, 3, radius)
        pixels = blur_pass(pixels, width, height, 3, stride, radius)
    return pixels


def blurred_background(
    image: BackgroundImage, width: int, height: int, zoom: float, x: float, y: float, blur: int,
    resolution: int = 300,
) -> BackgroundImage:
    # Filter a bounded preview of the visible crop to keep resize costs predictable.
    factor = min(1.0, resolution / max(width, height))
    sample_width, sample_height = max(1, round(width * factor)), max(1, round(height * factor))
    columns, rows = image.cover_samples(sample_width, sample_height, zoom, x, y)
    pixels = b"".join(image.rgb[row + column:row + column + 3] for row in rows for column in columns)
    radius = max(1, round(blur * factor * 0.7))
    pixels = blur_rgb(pixels, sample_width, sample_height, radius)
    return BackgroundImage(sample_width, sample_height, pixels)


def win_api(lib, name, result, *args):
    function = getattr(lib, name)
    function.argtypes = args
    function.restype = result
    return function


class WindowsShell:
    """Keep Tk's borderless wrapper on the taskbar and receive notification-area events."""

    TRAY_MESSAGE = 0x8000 + 51

    class IconData(ctypes.Structure):
        # NOTIFYICONDATAW v1, using the original 64-character tooltip.
        _fields_ = [
            ("size", wintypes.DWORD), ("window", wintypes.HWND), ("id", wintypes.UINT),
            ("flags", wintypes.UINT), ("message", wintypes.UINT), ("icon", wintypes.HICON),
            ("tip", wintypes.WCHAR * 64),
        ]

    def __init__(self, widget):
        self.widget = widget
        w = wintypes
        user = ctypes.WinDLL("user32")
        controls = ctypes.WinDLL("comctl32")
        shell = ctypes.WinDLL("shell32")
        api = win_api
        ancestor = api(user, "GetAncestor", w.HWND, w.HWND, w.UINT)
        self.hwnd = ancestor(widget.root.winfo_id(), 2)
        get_style = api(user, "GetWindowLongW", w.LONG, w.HWND, ctypes.c_int)
        set_style = api(user, "SetWindowLongW", w.LONG, w.HWND, ctypes.c_int, w.LONG)
        # Set WS_EX_APPWINDOW, clear WS_EX_TOOLWINDOW before the first ShowWindow.
        set_style(self.hwnd, -20, (get_style(self.hwnd, -20) | 0x40000) & ~0x80)
        set_style(self.hwnd, -16, get_style(self.hwnd, -16) | 0x20000)  # WS_MINIMIZEBOX
        self.show = api(user, "ShowWindow", w.BOOL, w.HWND, ctypes.c_int)
        self.foreground = api(user, "SetForegroundWindow", w.BOOL, w.HWND)
        self.restart = api(user, "RegisterWindowMessageW", w.UINT, w.LPCWSTR)("TaskbarCreated")
        send = api(user, "SendMessageW", w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        icon = send(self.hwnd, 0x7F, 0, 0)  # WM_GETICON, ICON_SMALL
        self.data = self.IconData(ctypes.sizeof(self.IconData), self.hwnd, 1, 7,
                                  self.TRAY_MESSAGE, icon, "Codex Context Watcher")
        self.notify = api(shell, "Shell_NotifyIconW", w.BOOL, w.DWORD, ctypes.POINTER(self.IconData))
        args = (w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        proc = ctypes.WINFUNCTYPE(w.LPARAM, *args, w.WPARAM, w.WPARAM)
        self.default = api(controls, "DefSubclassProc", w.LPARAM, *args)
        install = api(controls, "SetWindowSubclass", w.BOOL, w.HWND, proc, w.WPARAM, w.WPARAM)
        self.remove = api(controls, "RemoveWindowSubclass", w.BOOL, w.HWND, proc, w.WPARAM)
        self.callback = proc(self.window_message)
        self.installed = bool(icon and install(self.hwnd, self.callback, 1, 0))
        self.ensure_icon()

    def ensure_icon(self):
        return self.installed and (self.notify(1, self.data) or self.notify(0, self.data))

    def window_message(self, hwnd, message, wp, lp, subclass, data):
        if message == self.TRAY_MESSAGE and wp == self.data.id:
            if lp == 0x0202:  # WM_LBUTTONUP
                self.widget.root.after_idle(self.widget.show_widget)
            elif lp == 0x0205:  # WM_RBUTTONUP
                self.widget.root.after_idle(self.widget.show_tray_menu)
            return 0
        if self.restart and message == self.restart:
            self.widget.root.after_idle(self.restore_icon)
        return self.default(hwnd, message, wp, lp)

    def restore_icon(self):
        if not self.ensure_icon() and self.widget.root.state() == "withdrawn":
            self.widget.show_widget()

    def close(self):
        if self.installed:
            self.notify(2, self.data)
            self.remove(self.hwnd, self.callback, 1)
            self.installed = False


class ResizePreview:
    """Present the complete Tk client area and its new bounds in one Windows update."""

    def __init__(self, root, corner_key, alpha):
        user = ctypes.WinDLL("user32", use_last_error=True)
        gdi = ctypes.WinDLL("gdi32", use_last_error=True)
        w = wintypes
        api = win_api
        ancestor = api(user, "GetAncestor", w.HWND, w.HWND, w.UINT)
        self.owner = ancestor(root.winfo_id(), 2)  # GA_ROOT
        create = api(user, "CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                     w.INT, w.INT, w.INT, w.INT, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
        self.destroy = api(user, "DestroyWindow", w.BOOL, w.HWND)
        self.show = api(user, "ShowWindow", w.BOOL, w.HWND, w.INT)
        self.rect = api(user, "GetWindowRect", w.BOOL, w.HWND, ctypes.POINTER(w.RECT))
        self.get_dc = api(user, "GetDC", w.HDC, w.HWND)
        self.release = api(user, "ReleaseDC", w.INT, w.HWND, w.HDC)
        self.create_dc = api(gdi, "CreateCompatibleDC", w.HDC, w.HDC)
        self.bitmap = api(gdi, "CreateCompatibleBitmap", w.HBITMAP, w.HDC, w.INT, w.INT)
        self.select = api(gdi, "SelectObject", w.HGDIOBJ, w.HDC, w.HGDIOBJ)
        self.delete = api(gdi, "DeleteObject", w.BOOL, w.HGDIOBJ)
        self.delete_dc = api(gdi, "DeleteDC", w.BOOL, w.HDC)
        self.copy = api(gdi, "BitBlt", w.BOOL, w.HDC, w.INT, w.INT, w.INT, w.INT,
                        w.HDC, w.INT, w.INT, w.DWORD)
        self.update = api(user, "UpdateLayeredWindow", w.BOOL, w.HWND, w.HDC, ctypes.POINTER(w.POINT),
                          ctypes.POINTER(w.SIZE), w.HDC, ctypes.POINTER(w.POINT), w.DWORD, w.LPVOID, w.DWORD)
        self.key = sum((v // 257) << (8 * i) for i, v in enumerate(root.winfo_rgb(corner_key)))
        self.blend = (ctypes.c_ubyte * 4)(0, 0, round(alpha * 255), 0)
        # Layered, click-through, non-activating tool window owned by the widget.
        self.hwnd = create(0x80000 | 0x20 | 0x08000000 | 0x80, "STATIC", "", 0x80000000,
                           0, 0, 0, 0, self.owner, None, None, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())

    def present(self):
        rect = wintypes.RECT()
        if not self.rect(self.owner, ctypes.byref(rect)):
            return False
        position = wintypes.POINT(rect.left, rect.top)
        size = wintypes.SIZE(rect.right - rect.left, rect.bottom - rect.top)
        # Read only our redirected window surface, including its child controls.
        source = self.get_dc(self.owner)
        if not source:
            return False
        memory = bitmap = old = None
        try:
            memory = self.create_dc(source)
            bitmap = self.bitmap(source, size.cx, size.cy) if memory else None
            old = self.select(memory, bitmap) if bitmap else None
            if not old or not self.copy(memory, 0, 0, size.cx, size.cy, source, 0, 0, 0xCC0020):
                return False
            return self.update(self.hwnd, None, position, size, memory, wintypes.POINT(),
                               self.key, self.blend, 3)  # ULW_COLORKEY | ULW_ALPHA
        finally:
            if old:
                self.select(memory, old)
            if bitmap:
                self.delete(bitmap)
            if memory:
                self.delete_dc(memory)
            self.release(self.owner, source)

    def close(self):
        self.destroy(self.hwnd)


class WindowsBackdrop:
    """Read only the pixels behind the widget, with its HWND excluded from composition capture."""

    CAPTURE_FLAGS = 0x40CC0020  # SRCCOPY | CAPTUREBLT
    EXCLUDE_FROM_CAPTURE = 0x11
    EXTENDED_FRAME_BOUNDS = 9

    def __init__(self, client_window: int):
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        win = wintypes

        api = win_api

        ancestor = api(user32, "GetAncestor", win.HWND, win.HWND, win.UINT)
        self.hwnd = ancestor(client_window, 2)  # GA_ROOT
        self.set_affinity = api(user32, "SetWindowDisplayAffinity", win.BOOL, win.HWND, win.DWORD)
        self.visible = api(user32, "IsWindowVisible", win.BOOL, win.HWND)
        self.metrics = api(user32, "GetSystemMetrics", ctypes.c_int, ctypes.c_int)
        self.get_dc = api(user32, "GetDC", win.HDC, win.HWND)
        self.release_dc = api(user32, "ReleaseDC", ctypes.c_int, win.HWND, win.HDC)
        self.bounds = api(dwmapi, "DwmGetWindowAttribute", ctypes.c_long,
                          win.HWND, win.DWORD, ctypes.c_void_p, win.DWORD)
        self.flush = api(dwmapi, "DwmFlush", ctypes.c_long)
        self.create_dc = api(gdi32, "CreateCompatibleDC", win.HDC, win.HDC)
        self.delete_dc = api(gdi32, "DeleteDC", win.BOOL, win.HDC)
        self.create_bitmap = api(gdi32, "CreateDIBSection", win.HBITMAP, win.HDC, ctypes.c_void_p,
                                 win.UINT, ctypes.POINTER(ctypes.c_void_p), win.HANDLE, win.DWORD)
        self.select = api(gdi32, "SelectObject", win.HANDLE, win.HDC, win.HANDLE)
        self.delete = api(gdi32, "DeleteObject", win.BOOL, win.HANDLE)
        self.stretch_mode = api(gdi32, "SetStretchBltMode", ctypes.c_int, win.HDC, ctypes.c_int)
        self.stretch = api(gdi32, "StretchBlt", win.BOOL, win.HDC,
                           ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, win.HDC,
                           ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, win.DWORD)
        self.excluded = False
        self.last_capture = None
        self.last_image = None

    def close(self):
        if self.excluded:
            self.set_affinity(self.hwnd, 0)
            self.excluded = False
        self.last_capture = self.last_image = None

    def screen_pixels(self, left, top, width, height, out_width, out_height) -> bytes | None:
        screen = self.get_dc(None)
        if not screen:
            return None
        memory = bitmap = old = None
        try:
            memory = self.create_dc(screen)
            if not memory:
                return None
            # A top-down 32-bit DIB contains packed BGRX pixels.
            header = ctypes.create_string_buffer(struct.pack(
                "<IiiHHIIiiII", 40, out_width, -out_height, 1, 32, 0, 0, 0, 0, 0, 0,
            ))
            address = ctypes.c_void_p()
            bitmap = self.create_bitmap(memory, header, 0, ctypes.byref(address), None, 0)
            if not bitmap or not address.value:
                return None
            old = self.select(memory, bitmap)
            if not old:
                return None
            self.stretch_mode(memory, 4)  # HALFTONE
            if not self.stretch(memory, 0, 0, out_width, out_height, screen,
                                left, top, width, height, self.CAPTURE_FLAGS):
                return None
            raw = ctypes.string_at(address, out_width * out_height * 4)
            rgb = bytearray(out_width * out_height * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
            return bytes(rgb)
        finally:
            if old:
                self.select(memory, old)
            if bitmap:
                self.delete(bitmap)
            if memory:
                self.delete_dc(memory)
            self.release_dc(None, screen)

    def capture(self, widget_width: int, blur: int, resolution: int) -> BackgroundImage | None:
        if not self.hwnd or not self.visible(self.hwnd):
            return None
        rect = wintypes.RECT()
        if self.bounds(self.hwnd, self.EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect)):
            return None
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if min(width, height) < 1:
            return None
        physical_blur = blur * width / max(1, widget_width)
        pad = round(physical_blur * 1.5)
        screen_left, screen_top = self.metrics(76), self.metrics(77)  # virtual desktop bounds
        screen_right = screen_left + self.metrics(78)
        screen_bottom = screen_top + self.metrics(79)
        if (rect.left >= screen_right or rect.right <= screen_left
                or rect.top >= screen_bottom or rect.bottom <= screen_top):
            return None
        left, top = max(screen_left, rect.left - pad), max(screen_top, rect.top - pad)
        right, bottom = min(screen_right, rect.right + pad), min(screen_bottom, rect.bottom + pad)
        if left >= right or top >= bottom:
            return None

        factor = min(1.0, resolution / max(width, height))
        out_width = max(1, round((right - left) * factor))
        out_height = max(1, round((bottom - top) * factor))
        if not self.excluded:
            # Excluding the Tk window prevents its own pixels from feeding back into the blur.
            if not self.set_affinity(self.hwnd, self.EXCLUDE_FROM_CAPTURE):
                return None
            self.excluded = True
            self.flush()
        raw = self.screen_pixels(left, top, right - left, bottom - top, out_width, out_height)
        if raw is None:
            self.close()
            return None

        # Filter the padded region, then align it to the full window even at a screen edge.
        x_scale, y_scale = out_width / (right - left), out_height / (bottom - top)
        x0 = round((rect.left - left) * x_scale)
        y0 = round((rect.top - top) * y_scale)
        crop_width = max(1, round(width * x_scale))
        crop_height = max(1, round(height * y_scale))
        radius = max(1, round(physical_blur * factor * 0.65))
        cache_key = (raw, out_width, out_height, x0, crop_width, y0, crop_height, radius)
        if cache_key != self.last_capture:
            blurred = blur_rgb(raw, out_width, out_height, radius)
            stride = out_width * 3
            x1 = x0 + crop_width
            left_fill = max(0, -x0)
            right_fill = max(0, x1 - out_width)
            rows = []
            for y in range(y0, y0 + crop_height):
                offset = min(out_height - 1, max(0, y)) * stride
                row = blurred[offset:offset + stride]
                center = row[max(0, x0) * 3:min(out_width, x1) * 3]
                rows.append(row[:3] * left_fill + center + row[-3:] * right_fill)
            self.last_capture = cache_key
            self.last_image = BackgroundImage(crop_width, crop_height, b"".join(rows))
        return self.last_image


def load_background_image(path: Path | None, contents: bytes | None = None) -> BackgroundImage:
    # System.Drawing supplies the JPEG and PNG decoders on Windows.
    ps = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$stream = $null
if ($env:CODEX_WIDGET_IMAGE_FILE) {
    $image = [Drawing.Image]::FromFile($env:CODEX_WIDGET_IMAGE_FILE)
} else {
    $stream = [IO.MemoryStream]::new()
    [Console]::OpenStandardInput().CopyTo($stream)
    $stream.Position = 0
    $image = [Drawing.Image]::FromStream($stream)
}
try {
    $scale = [Math]::Min(1.0, 1440.0 / [Math]::Max($image.Width, $image.Height))
    $width = [Math]::Max(1, [int]($image.Width * $scale))
    $height = [Math]::Max(1, [int]($image.Height * $scale))
    $bitmap = [Drawing.Bitmap]::new($width, $height, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        $graphics = [Drawing.Graphics]::FromImage($bitmap)
        try {
            $graphics.Clear([Drawing.Color]::Black)
            $graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $graphics.DrawImage($image, 0, 0, $width, $height)
        } finally { $graphics.Dispose() }
        $bitmap.Save([Console]::OpenStandardOutput(), [Drawing.Imaging.ImageFormat]::Bmp)
    } finally { $bitmap.Dispose() }
} finally {
    $image.Dispose()
    if ($stream) { $stream.Dispose() }
}
"""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            env=os.environ | {"CODEX_WIDGET_IMAGE_FILE": str(path.resolve()) if path else ""},
            input=contents, capture_output=True, check=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        data = result.stdout
        offset = struct.unpack_from("<I", data, 10)[0]
        width, height, planes, bits, compression = struct.unpack_from("<iiHHI", data, 18)
        if data[:2] != b"BM" or width < 1 or height < 1 or (planes, bits, compression) != (1, 24, 0):
            raise ValueError
        stride = (width * 3 + 3) & ~3
        if offset + height * stride > len(data):
            raise ValueError
        rgb = bytearray(width * height * 3)
        for y in range(height):
            row_start = offset + (height - 1 - y) * stride
            scan = data[row_start:row_start + width * 3]
            start = y * width * 3
            end = start + width * 3
            rgb[start:end:3], rgb[start + 1:end:3], rgb[start + 2:end:3] = scan[2::3], scan[1::3], scan[0::3]
        return BackgroundImage(width, height, bytes(rgb))
    except (OSError, struct.error, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError("Не удалось открыть картинку. Выберите доступный файл PNG, JPEG, BMP, GIF или TIFF.") from exc


def background_png(image: BackgroundImage) -> bytes:
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", binascii.crc32(tag + data))

    stride = image.width * 3
    rows = b"".join(b"\x00" + image.rgb[offset:offset + stride]
                    for offset in range(0, len(image.rgb), stride))
    header = struct.pack(">IIBBBBB", image.width, image.height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def read_theme_file(path: Path, language: str = "ru") -> tuple[dict, bytes | None]:
    if path.stat().st_size > THEME_FILE_LIMIT:
        raise ValueError("Файл темы превышает 12 МиБ.")
    data = read_json(path)
    if data.get("format") != THEME_FORMAT or data.get("version") != 1 or not isinstance(data.get("theme"), dict):
        raise ValueError("Выберите JSON-файл темы виджета версии 1.")
    theme = theme_values(data["theme"], language)
    encoded = data.get("image_png")
    if encoded is None:
        return theme, None
    try:
        if not isinstance(encoded, str):
            raise ValueError
        png = base64.b64decode(encoded, validate=True)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError
    except (ValueError, binascii.Error) as exc:
        raise ValueError("Фоновая картинка в JSON повреждена.") from exc
    return theme, png


def card_pixels(
    width: int, height: int, colors: tuple, radius: int, keyed: bool,
    card_opacity: float, background: BackgroundImage | None, dimming: float,
    framing: tuple[float, float, float] = (1.0, 0.5, 0.5), inset: int = CARD_INSET,
    desktop: BackgroundImage | None = None, glass_tint: float = 0.40,
) -> bytes:
    start, end, panel, key = colors
    radius = min(radius, width // 2, height // 2)
    inner_radius = max(0, radius - inset)
    inner_width, inner_height = width - 2 * inset, height - 2 * inset
    rows = bytearray(f"P6 {width} {height} 255\n".encode("ascii"))
    panel_bytes = bytes(panel)
    width_units = max(1, width - 1)
    if desktop:
        desktop_x = [3 * min(desktop.width - 1, column * desktop.width // width) for column in range(width)]
        desktop_y = [3 * desktop.width * min(desktop.height - 1, row * desktop.height // height) for row in range(height)]
    if background:
        columns, source_rows = background.cover_samples(width, height, *framing)
        photo = background.rgb
        dark = bytes(round(value * (1 - dimming)) for value in range(256))

    for y in range(height):
        vertical = y / max(1, height - 1)
        shade = 1 - 0.48 * vertical
        x = 0
        middle_row = inset <= y < height - inset
        while x < width:
            if card_opacity == 1 and x == inset + inner_radius and middle_row:
                count = inner_width - 2 * inner_radius
                if count > 0:
                    rows.extend(panel_bytes * count)
                    x += count
                    continue
            if keyed and radius and corner_distance(x, y, width, height, radius) > radius + 0.35:
                rows.extend(key)
                x += 1
                continue
            inside = card_opacity > 0 and middle_row and inset <= x < width - inset
            inside = inside and corner_distance(
                x - inset, y - inset, inner_width, inner_height, inner_radius,
            ) <= inner_radius + 0.4
            if inside and card_opacity == 1:
                pixel = panel
            else:
                if background:
                    index = source_rows[y] + columns[x]
                    pixel = (dark[photo[index]], dark[photo[index + 1]], dark[photo[index + 2]])
                else:
                    blend = 0.18 * vertical + 0.82 * (x / width_units)
                    transition = min(1, max(0, (blend - 0.28) / 0.44))
                    blend = 0.65 * blend + 0.35 * transition * transition * (3 - 2 * transition)
                    pixel = tuple(round((a + (b - a) * blend) * shade) for a, b in zip(start, end))
                if desktop:
                    index = desktop_y[y] + desktop_x[x]
                    base = desktop.rgb[index:index + 3]
                    pixel = tuple(round(a + (b - a) * glass_tint) for a, b in zip(base, pixel))
                if inside:
                    pixel = tuple(round(a + (b - a) * card_opacity) for a, b in zip(pixel, panel))
            if pixel == key:
                pixel = (*pixel[:2], pixel[2] ^ 1)
            rows.extend(pixel)
            x += 1

    return bytes(rows)


def display_backdrop(scene: BackgroundImage, width: int, height: int, radius: int, key: tuple,
                     *, preview=False) -> bytes:
    # Scale the already composed scene, then clip at the actual window size.
    radius = min(radius, width // 2, height // 2)
    corners = [next(x for x in range(radius + 1) if
                    corner_distance(x, y, width, height, radius) <= radius + 0.35)
               for y in range(radius)]
    # Build the RGB byte mapping once instead of allocating one slice per pixel per row.
    stretch = None
    if scene.width != width:
        stretch = itemgetter(*(3 * (x * scene.width // width) + channel
                               for x in range(width) for channel in range(3)))
    header = f"P6 {width} {height} 255\n".encode("ascii")
    pixels = bytearray(header)
    transparent = bytes(key)
    previous = None
    scanline = b""
    # Bound the number of scanlines stretched during a drag, keeping corner clipping exact.
    rows = min(scene.height, 112) if preview else scene.height
    for y in range(height):
        source_y = (y * rows // height) * scene.height // rows
        if source_y != previous:
            start = source_y * scene.width * 3
            source_row = scene.rgb[start:start + scene.width * 3]
            if transparent in source_row:
                visible = bytes((*key[:2], key[2] ^ 1))
                source_row = b"".join(
                    visible if source_row[i:i + 3] == transparent else source_row[i:i + 3]
                    for i in range(0, len(source_row), 3)
                )
            scanline = bytes(stretch(source_row)) if stretch else source_row
            previous = source_y
        edge_y = min(y, height - 1 - y)
        clipped = corners[edge_y] if edge_y < radius else 0
        if clipped:
            pixels.extend(transparent * clipped)
            pixels.extend(scanline[clipped * 3:(width - clipped) * 3])
            pixels.extend(transparent * clipped)
        else:
            pixels.extend(scanline)
    return bytes(pixels)


@dataclass(frozen=True)
class ResizeOrigin:
    edge: str
    pointer_x: int
    pointer_y: int
    left: int
    top: int
    width: int
    height: int
    manual_size: tuple[int | None, int | None]


class CodexWidget:
    def __init__(self):
        self.cfg = load_cfg()
        self.style_cfg = self.cfg
        self.backdrop_image = None
        self.resize_scene = None
        self.backdrop_key = None
        self.backdrop_job = None
        self.backdrop_is_preview = False
        self.blur_key = None
        self.blur_image = None
        self.desktop_backdrop = None
        self.image_cache = {}
        self.preview_image = None
        self.settings = None
        self.resize_origin = None
        self.resize_preview = None
        self.threshold_focus = None
        self.threshold_drag = None
        self.threshold_preview = None
        self.threshold_job = None
        self.threshold_popup = None
        self.manual_size = (self.cfg["width"], self.cfg["height"])
        self.lines = {}
        self.fonts = {}
        self.notifications = read_json(NOTIFICATIONS_PATH)
        self.notifications_dirty = False
        self.logs: dict[Path, SessionLog] = {}
        self.thread_sessions: dict[str, SessionLog] = {}
        self.recent_paths: set[Path] = set()
        self.next_discovery = 0.0
        self.names = {}
        self.projects = ({}, {})
        self.names_stamp = None
        self.projects_stamp = None
        self.desktop_stamp = None
        self.desktop_route = None
        self.desktop_thread = None
        self.desktop_rollouts: set[Path] | None = None
        self.note_thread = None
        self.note_value = ""
        self.note_load_error = False
        self.pending_notes = {}
        self.note_save_job = None
        self.minimized = False
        self.drag_offset = (0, 0)
        self.moving_window = False
        self.selected_path: Path | None = None
        self.selected_context = ("", "")

        self.root = tk.Tk()
        self.root.withdraw()
        self.shell = None
        self.tray_menu = None
        # Keep the window mapped for layout and desktop capture, but hide the unfinished frame.
        self.root.attributes("-alpha", 0.0)
        self.root.title("Codex Context Watcher")
        self.root.overrideredirect(True)
        self.root.bind("<Map>", self.on_restore)
        self.root.protocol("WM_DELETE_WINDOW", self.request_close)
        icons = [tk.PhotoImage(master=self.root, data=data) for data in APP_ICONS]
        self.root.iconphoto(True, *icons)
        self.root.iconphoto(False, *icons)
        self.root.geometry(f"+{self.cfg['x']}+{self.cfg['y']}")
        self.rounded_window = sys.platform == "win32"
        self.corner_key = None

        self.canvas = tk.Canvas(self.root, width=314, height=198, highlightthickness=0, borderwidth=0, bg=CORNER_KEY)
        self.canvas.pack(fill="both", expand=True)
        self.backdrop_item = self.canvas.create_image(0, 0, anchor="nw")
        self.labels = {
            name: self.canvas.create_text(0, 0, anchor="nw")
            for name in ("project", "chat", "stats", "budget", "details")
        }
        self.context_labels = {
            name: self.canvas.create_text(0, 0, anchor="ne")
            for name in ("budget", "details")
        }
        self.track = self.canvas.create_line(0, 0, 0, 0, width=6, capstyle="round")
        self.bar = self.canvas.create_line(0, 0, 0, 0, width=6, capstyle="round", state="hidden")
        self.threshold_mark = self.canvas.create_line(0, 0, 0, 0, width=2, capstyle="round", state="hidden")
        self.grip_lines = [self.canvas.create_line(0, 0, 0, 0, width=1) for _ in range(2)]

        self.btn_close = tk.Label(self.canvas, text=" ✕ ", cursor="hand2")
        self.btn_close.bind("<Button-1>", lambda _event: self.request_close())
        self.btn_cfg = tk.Label(self.canvas, text=" ⚙ ", cursor="hand2")
        self.btn_cfg.bind("<Button-1>", lambda _event: self.open_settings())

        self.btn_minimize = tk.Label(self.canvas, text=" − ", cursor="hand2")
        self.btn_minimize.bind("<Button-1>", lambda _event: self.minimize())
        self.close_item = self.canvas.create_window(0, 0, anchor="ne", window=self.btn_close)
        self.settings_item = self.canvas.create_window(0, 0, anchor="ne", window=self.btn_cfg)
        self.minimize_item = self.canvas.create_window(0, 0, anchor="ne", window=self.btn_minimize)

        self.note_caption = self.canvas.create_text(0, 0, anchor="nw", text=self.tr("Заметки по чату"))
        self.note_editor = tk.Text(
            self.canvas, wrap="word", undo=True, width=1, height=1,
            relief="flat", borderwidth=0, highlightthickness=1, padx=8, pady=6,
        )
        self.note_item = self.canvas.create_window(0, 0, anchor="nw", window=self.note_editor)
        self.note_editor.bind("<<Modified>>", self.on_note_modified)

        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.canvas.bind("<Motion>", self.update_resize_cursor)
        self.canvas.bind("<Button-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.end_drag)
        self.canvas.bind("<Left>", self.step_threshold)
        self.canvas.bind("<Right>", self.step_threshold)
        self.canvas.bind("<Button-3>", self.threshold_menu)
        for widget in (self.btn_cfg, self.btn_close, self.btn_minimize):
            widget.bind("<Enter>", self.on_control_hover)
            widget.bind("<Leave>", self.on_control_hover)
        self.apply_style()
        self.update_desktop_route()
        self.tick()
        self.root.update_idletasks()
        if self.rounded_window:
            self.shell = WindowsShell(self)
            self.root.bind("<Unmap>", self.on_unmap)
        self.root.deiconify()
        self.root.after(DESKTOP_POLL_MS, self.poll_desktop_route)

    def tr(self, text: str) -> str:
        return translate(text, self.cfg["language"])

    def format_tokens(self, count: int) -> str:
        return token_text(count, self.cfg["language"])

    def request_close(self):
        if self.cfg["close_to_tray"] and self.shell:
            if self.shell.ensure_icon():
                self.prepare_minimize()
                if self.settings is not None:
                    self.settings.withdraw()
                self.root.withdraw()
            else:
                # Explorer may be unavailable. Never hide the only way back.
                self.minimize()
            return
        self.close()

    def show_widget(self):
        self.root.deiconify()
        self.root.lift()
        if self.shell:
            self.shell.foreground(self.shell.hwnd)
        if self.settings is not None:
            self.settings.deiconify()
            self.settings.lift()

    def show_tray_menu(self):
        if self.tray_menu is not None:
            self.tray_menu.destroy()
        menu = self.tray_menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(label=self.tr("Показать виджет"), command=self.show_widget)
        menu.add_command(label=self.tr("Настройки"), command=self.show_settings)
        menu.add_separator()
        menu.add_command(label=self.tr("Выход"), command=lambda: self.root.after_idle(self.close))
        self.shell.foreground(self.shell.hwnd)
        try:
            menu.tk_popup(*self.root.winfo_pointerxy())
        finally:
            menu.grab_release()

    def show_settings(self):
        self.show_widget()
        self.open_settings()

    def close(self):
        self.stop_resize_preview()
        self.commit_threshold()
        self.remember_note()
        if not self.flush_notes():
            self.show_widget()
            messagebox.showerror(self.tr("Заметки по чату"), self.tr("Не удалось сохранить заметку. Попробуйте закрыть виджет ещё раз."), parent=self.root)
            return
        if self.desktop_backdrop is not None:
            self.desktop_backdrop.close()
        if self.shell:
            self.shell.close()
        self.root.destroy()

    def prepare_minimize(self):
        self.commit_threshold()
        self.remember_note()
        self.flush_notes()
        self.minimized = True
        if self.desktop_backdrop is not None:
            self.desktop_backdrop.close()
            self.desktop_backdrop = None

    def on_unmap(self, event):
        # Windows can also minimize the widget from its taskbar button or Win+D.
        if event.widget is self.root and not self.minimized and self.root.state() == "iconic":
            self.prepare_minimize()

    def minimize(self):
        if self.minimized:
            return
        self.prepare_minimize()
        if self.shell:
            self.shell.show(self.shell.hwnd, 6)  # SW_MINIMIZE, preserve the native wrapper
        else:
            self.root.overrideredirect(False)
            self.root.iconify()

    def on_restore(self, event):
        if event.widget is self.root and self.minimized and self.root.state() == "normal":
            self.root.after_idle(self.restore_widget)

    def restore_widget(self):
        if self.root.state() != "normal" or not self.minimized:
            return
        self.minimized = False
        if not self.shell:
            self.root.overrideredirect(True)
        self.backdrop_key = None
        self.queue_backdrop()

    def current_note_thread(self) -> str | None:
        if self.desktop_thread is not None:
            return self.desktop_thread
        if self.desktop_route is not None:
            match = re.fullmatch(r"/chatgpt/(?:c/)?([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})/?(?:[?#].*)?",
                                 self.desktop_route, re.I)
            if match:
                return "chatgpt:" + match.group(1).lower()
        return None

    def load_note_for_chat(self):
        thread_id = self.current_note_thread()
        if thread_id == self.note_thread and not self.note_load_error:
            return
        if thread_id != self.note_thread:
            self.remember_note()
            self.flush_notes()
        self.note_thread = thread_id
        self.note_load_error = False
        text = ""
        if thread_id is not None:
            try:
                text = self.pending_notes[thread_id] if thread_id in self.pending_notes else read_chat_note(thread_id)
            except (OSError, sqlite3.Error):
                self.note_load_error = True

        self.note_value = text
        self.note_editor.configure(state="normal")
        self.note_editor.delete("1.0", "end")
        self.note_editor.insert("1.0", text)
        self.note_editor.edit_reset()
        self.note_editor.edit_modified(False)
        if thread_id is None or self.note_load_error:
            self.note_editor.configure(state="disabled")
        self.update_note_caption()

    def update_note_caption(self):
        label = self.tr("Заметки по чату")
        if self.note_load_error:
            label += self.tr(" · не удалось загрузить")
        elif self.note_thread in self.pending_notes and self.note_save_job is None:
            label += self.tr(" · не удалось сохранить")
        self.canvas.itemconfigure(self.note_caption, text=label)

    def remember_note(self):
        if self.note_thread is None or self.note_load_error:
            return
        text = self.note_editor.get("1.0", "end-1c")
        if text != self.note_value:
            self.pending_notes[self.note_thread] = text
            self.note_value = text

    def on_note_modified(self, _event):
        if not self.note_editor.edit_modified():
            return
        self.note_editor.edit_modified(False)
        self.remember_note()
        if self.pending_notes:
            if self.note_save_job is not None:
                self.root.after_cancel(self.note_save_job)
            self.note_save_job = self.root.after(500, self.flush_notes)
        self.layout_card()

    def note_rows(self, width: int) -> int:
        font = self.fonts["budget"][1]
        rows = 0
        for line in self.note_value.split("\n", 12):
            rows += 1
            occupied = 0
            for word in re.findall(r"\S+\s*|\s+", line.expandtabs()):
                pixels = font.measure(word)
                if occupied and occupied + pixels > width:
                    rows += 1
                    occupied = 0
                extra = max(0, pixels - 1) // width
                rows += extra
                occupied += pixels - extra * width
                if rows >= 12:
                    return 12
            if rows >= 12:
                return 12
        return max(4, rows)

    def flush_notes(self) -> bool:
        if self.note_save_job is not None:
            self.root.after_cancel(self.note_save_job)
            self.note_save_job = None
        if self.pending_notes:
            try:
                save_chat_notes(self.pending_notes)
            except (OSError, sqlite3.Error):
                self.update_note_caption()
                return False
            self.pending_notes.clear()
        self.update_note_caption()
        return True

    def resize_edge(self, event) -> str:
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        dx, dy = min(event.x, width - 1 - event.x), min(event.y, height - 1 - event.y)
        horizontal = "w" if event.x < width / 2 else "e"
        vertical = "n" if event.y < height / 2 else "s"
        if max(dx, dy) < 24:
            return vertical + horizontal
        if dx < 12:
            return horizontal
        return vertical if dy < 12 else ""

    def threshold_policy(self, session):
        if not session:
            return self.cfg
        if self.threshold_preview and self.threshold_preview[0] == session.key:
            return self.threshold_preview[1]
        return self.cfg["chat_limits"].get(session.key, self.cfg)

    def on_scale(self, event):
        session = self.selected_session()
        if not session or not session.capacity:
            return False
        start, y, end, _ = self.canvas.coords(self.track)
        return start - 6 <= event.x <= end + 6 and abs(event.y - y) <= 9

    def preview_threshold(self, session, value):
        mode = self.threshold_policy(session)["limit_mode"]
        maximum = 100 if mode == "percent" else session.capacity
        field = "limit_percent" if mode == "percent" else "limit"
        policy = {"limit_mode": mode, field: max(1, min(maximum, value))}
        self.threshold_preview = (session.key, policy)
        self.render_selected()

    def commit_threshold(self):
        if self.threshold_job is not None:
            self.root.after_cancel(self.threshold_job)
            self.threshold_job = None
        if self.threshold_preview is None:
            return
        key, policy = self.threshold_preview
        self.threshold_preview = None
        limits = self.cfg["chat_limits"].copy()
        if policy is None:
            limits.pop(key, None)
        else:
            limits[key] = policy
        try:
            save_cfg(self.cfg | {"chat_limits": limits})
            self.cfg["chat_limits"] = limits
        except OSError as exc:
            messagebox.showerror(self.tr("Не удалось сохранить порог"), str(exc), parent=self.root)
        self.render_selected()

    def threshold_menu(self, event):
        if self.threshold_drag or not self.on_scale(event):
            return
        self.commit_threshold()
        key = self.selected_session().key

        def reset():
            self.threshold_preview = (key, None)
            self.commit_threshold()

        if self.threshold_popup is not None:
            self.threshold_popup.destroy()
        menu = self.threshold_popup = tk.Menu(self.canvas, tearoff=False)
        menu.add_command(label=self.tr("Вернуть порог по умолчанию"), command=reset,
                         state="normal" if key in self.cfg["chat_limits"] else "disabled")
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def step_threshold(self, event):
        session = self.selected_session()
        if self.threshold_drag or not session or not session.capacity or session.key != self.threshold_focus:
            return
        policy = self.threshold_policy(session)
        percent = policy["limit_mode"] == "percent"
        value = policy["limit_percent"] if percent else min(session.capacity, policy["limit"])
        step = 1 if percent else 1000
        self.preview_threshold(session, value + (step if event.keysym == "Right" else -step))
        if self.threshold_job is not None:
            self.root.after_cancel(self.threshold_job)
        self.threshold_job = self.root.after(400, self.commit_threshold)
        return "break"

    def drag_threshold(self, event):
        session = self.selected_session()
        key, offset = self.threshold_drag
        if not session or session.key != key or key != self.threshold_focus or not session.capacity:
            return
        start, _, end, _ = self.canvas.coords(self.track)
        fraction = (event.x - offset - start) / (end - start)
        if self.threshold_policy(session)["limit_mode"] == "percent":
            value = round(fraction * 100)
        else:
            value = session.capacity if fraction >= 1 else round(fraction * session.capacity / 1000) * 1000
        self.preview_threshold(session, value)

    def update_resize_cursor(self, event):
        cursor = "size_we" if self.on_scale(event) else RESIZE_CURSORS.get(self.resize_edge(event), "")
        self.canvas.configure(cursor=cursor)

    def start_drag(self, event):
        self.commit_threshold()
        self.threshold_focus = None
        if self.on_scale(event):
            self.canvas.focus_force()
            self.threshold_focus = self.selected_session().key
            mark = self.canvas.coords(self.threshold_mark)[0]
            grab = self.canvas.itemcget(self.threshold_mark, "state") == "normal" and abs(mark - event.x) <= 6
            self.threshold_drag = (self.threshold_focus, event.x - mark if grab else 0)
            if not grab:
                self.drag_threshold(event)
            return
        edge = self.resize_edge(event)
        if edge:
            if self.backdrop_job is not None:
                self.root.after_cancel(self.backdrop_job)
                self.backdrop_job = None
            self.resize_origin = ResizeOrigin(
                edge, event.x_root, event.y_root, self.root.winfo_x(), self.root.winfo_y(),
                self.canvas.winfo_width(), self.canvas.winfo_height(), self.manual_size,
            )
        else:
            self.moving_window = True
            self.drag_offset = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def start_resize_preview(self):
        if not self.rounded_window:
            return
        try:
            self.resize_preview = ResizePreview(self.root, self.corner_key, self.style_cfg["alpha"])
            if self.resize_preview.present():
                self.resize_preview.show(self.resize_preview.hwnd, 4)  # SW_SHOWNOACTIVATE
                self.root.attributes("-alpha", 0.0)
                return
        except (OSError, AttributeError):
            pass
        self.stop_resize_preview()

    def stop_resize_preview(self):
        if self.resize_preview is not None:
            self.root.attributes("-alpha", float(self.style_cfg["alpha"]))
            self.resize_preview.close()
            self.resize_preview = None

    def on_drag(self, event):
        if self.threshold_drag:
            self.drag_threshold(event)
            return
        if self.resize_origin is not None:
            start = self.resize_origin
            if self.manual_size == start.manual_size and self.resize_preview is None:
                self.start_resize_preview()
            width, height = start.manual_size
            if start.edge not in ("n", "s"):
                dx = event.x_root - start.pointer_x
                width = start.width + (-dx if "w" in start.edge else dx)
            if start.edge not in ("e", "w"):
                dy = event.y_root - start.pointer_y
                height = start.height + (-dy if "n" in start.edge else dy)
            self.manual_size = (width, height)
            try:
                self.layout_card()
                self.root.update_idletasks()
                if self.resize_preview and self.note_editor.winfo_ismapped():
                    # Tk Text can reuse stale pixels when its parent moves and resizes
                    # together. Repaint the entire editor before capturing this frame.
                    editor = self.note_editor
                    editor.event_generate("<Expose>", x=0, y=0, width=editor.winfo_width(),
                                          height=editor.winfo_height(), count=0)
                    editor.update_idletasks()
                if self.resize_preview and not self.resize_preview.present():
                    self.stop_resize_preview()
            except Exception:
                self.stop_resize_preview()
                raise
        else:
            x = event.x_root - self.drag_offset[0]
            y = event.y_root - self.drag_offset[1]
            self.root.geometry(f"+{x}+{y}")
            if self.style_cfg["card_blur"]:
                self.queue_backdrop()

    def end_drag(self, event):
        if self.threshold_drag:
            self.threshold_drag = None
            self.commit_threshold()
            self.update_resize_cursor(event)
            return
        if self.resize_origin is not None:
            # A fast release can precede the final Configure event and its size constraints.
            self.root.update_idletasks()
            start = self.resize_origin
            w, h = int(self.canvas.cget("width")), int(self.canvas.cget("height"))
            self.manual_size = (
                w if w != start.width and start.edge not in ("n", "s") else start.manual_size[0],
                h if h != start.height and start.edge not in ("e", "w") else start.manual_size[1],
            )
            self.cfg["width"], self.cfg["height"] = self.manual_size
            self.resize_origin = None
            # Hand sizing back to the canvas for automatic changes in content height.
            self.root.geometry("")
            self.layout_card()
            self.update_resize_cursor(event)
            self.queue_backdrop()
        elif self.moving_window:
            self.moving_window = False
            if self.style_cfg["card_blur"]:
                self.queue_backdrop()
        self.root.update_idletasks()
        self.stop_resize_preview()
        self.cfg["x"] = self.root.winfo_x()
        self.cfg["y"] = self.root.winfo_y()
        save_cfg(self.cfg)

    def on_canvas_resize(self, _event):
        if self.resize_origin is not None:
            return  # The drag already laid out the entire target frame.
        self.layout_card()
        self.queue_backdrop()

    def queue_backdrop(self):
        if self.resize_origin is not None:
            return
        preview = self.moving_window
        if self.backdrop_job is not None:
            if preview and self.backdrop_is_preview:
                return
            self.root.after_cancel(self.backdrop_job)
        self.backdrop_is_preview = preview
        if self.backdrop_image is None:
            self.backdrop_job = self.root.after_idle(self.render_backdrop)
            return
        delay = 16 if preview else 55
        self.backdrop_job = self.root.after(delay, self.render_backdrop)

    def background(self, filename: str) -> BackgroundImage | None:
        if self.preview_image is not None and filename == self.preview_image[0]:
            return self.preview_image[1]
        if not filename:
            return None
        path = Path(filename)
        stamp = file_stamp(path)
        key = (filename, stamp)
        if key not in self.image_cache:
            if stamp is None:
                raise ValueError("Файл фоновой картинки недоступен.")
            image = load_background_image(path)
            if len(self.image_cache) >= 3:
                self.image_cache.pop(next(iter(self.image_cache)))
            self.image_cache[key] = image
        return self.image_cache[key]

    def render_backdrop(self, size=None):
        self.backdrop_job = None
        if self.minimized:
            return
        width, height = size or (self.canvas.winfo_width(), self.canvas.winfo_height())
        if min(width, height) <= 2 * CARD_INSET:
            return
        cfg = self.style_cfg
        palette = (cfg["gradient_start"], cfg["gradient_end"], cfg["bg_color"], self.corner_key)
        framing = (cfg["image_zoom"], cfg["image_x"], cfg["image_y"])
        photo_blur, card_blur = cfg["image_blur"], cfg["card_blur"]
        preview = self.resize_origin is not None or self.moving_window
        radius = cfg["corner_radius"]
        desktop = None
        glass_tint = cfg["glass_tint"]
        uses_glass = self.rounded_window and card_blur > 0 and cfg["card_opacity"] < 1 and glass_tint < 1
        if self.resize_origin is not None and self.resize_scene is not None:
            # Reuse the unclipped background. Reclip the corners at the target size.
            key_color = tuple(value // 257 for value in self.root.winfo_rgb(self.corner_key))
            data = display_backdrop(self.resize_scene, width, height, radius if self.rounded_window else 0,
                                    key_color, preview=True)
            self.set_backdrop(data, None)
            return
        if uses_glass and self.resize_origin is None:
            self.backdrop_is_preview = preview
            self.backdrop_job = self.root.after(30 if preview else 135, self.render_backdrop)
            try:
                if self.desktop_backdrop is None:
                    self.desktop_backdrop = WindowsBackdrop(self.root.winfo_id())
                desktop = self.desktop_backdrop.capture(width, card_blur, 100 if preview else 210)
            except (OSError, AttributeError):
                if self.desktop_backdrop is not None:
                    self.desktop_backdrop.close()
        elif self.desktop_backdrop is not None:
            self.desktop_backdrop.close()

        key = (width, height, palette, radius, cfg["background_image"], cfg["card_opacity"],
               cfg["image_dimming"], framing, photo_blur, card_blur, glass_tint, preview, desktop)
        if key == self.backdrop_key:
            return

        colors = tuple(tuple(value // 257 for value in self.root.winfo_rgb(color)) for color in palette)
        try:
            image = self.background(cfg["background_image"])
        except ValueError:
            image = None

        if image is not None and photo_blur:
            resolution = 112 if preview else 300
            blur_key = (image, width, height, framing, photo_blur, resolution)
            if blur_key != self.blur_key:
                self.blur_image = blurred_background(image, width, height, *framing, photo_blur, resolution)
                self.blur_key = blur_key
            image = self.blur_image
            framing = (1.0, 0.5, 0.5)
        else:
            self.blur_key = self.blur_image = None

        card_opacity, dimming = cfg["card_opacity"], cfg["image_dimming"]
        if preview or card_blur:
            resolution = 112 if preview else (240 if desktop else 340)
            scale = min(1.0, resolution / max(width, height))
            sample_width, sample_height = max(1, round(width * scale)), max(1, round(height * scale))
            sample = card_pixels(sample_width, sample_height, colors, round(radius * scale), False,
                                 card_opacity, image, dimming, framing, max(1, round(CARD_INSET * scale)),
                                 desktop=desktop, glass_tint=glass_tint)
            header = f"P6 {sample_width} {sample_height} 255\n".encode("ascii")
            rgb = sample[len(header):]
            if card_blur and desktop is None:
                rgb = blur_rgb(rgb, sample_width, sample_height, max(1, round(card_blur * scale * 0.7)))
            scene = BackgroundImage(sample_width, sample_height, rgb)
            self.resize_scene = scene
            data = display_backdrop(scene, width, height, radius if self.rounded_window else 0, colors[-1])
        else:
            self.resize_scene = None
            data = card_pixels(width, height, colors, radius, self.rounded_window,
                               card_opacity, image, dimming, framing)
        self.set_backdrop(data, key)

    def set_backdrop(self, data, key):
        first_frame = self.backdrop_image is None
        image = tk.PhotoImage(master=self.root, data=data, format="PPM")
        self.canvas.itemconfigure(self.backdrop_item, image=image)
        self.backdrop_image = image
        self.backdrop_key = key
        if first_frame:
            # Flush the canvas before a recurring glass refresh can delay the first paint.
            self.root.update_idletasks()
            self.root.attributes("-alpha", float(self.style_cfg["alpha"]))

    def on_control_hover(self, event):
        widget = event.widget
        cfg = self.style_cfg
        color = cfg["control_color"]
        if event.type == tk.EventType.Enter and str(widget.cget("state")) != "disabled":
            channels = self.root.winfo_rgb(color)
            color = "#" + "".join(f"{round(c / 257 * 0.82 + 255 * 0.18):02x}" for c in channels)
        widget.configure(bg=color)

    def apply_style(self, preview: dict | None = None):
        self.style_cfg = self.cfg if preview is None else self.cfg | preview
        cfg = self.style_cfg
        bg, ink, muted, control = (cfg[key] for key in ("bg_color", "text_color", "muted_color", "control_color"))
        font, size = cfg["font_family"], cfg["font_size"]
        if self.backdrop_image is not None:
            self.root.attributes("-alpha", float(cfg["alpha"]))
        self.root.attributes("-topmost", bool(cfg["topmost"]))
        # Reserve a color absent from the editable palette for Windows color-key clipping.
        palette = {str(cfg[key]).lower() for key in PALETTES["Закат"]}
        corner_key = next(color for color in (CORNER_KEY, *(f"#0100{i:02x}" for i in range(3, 16)))
                          if color not in palette)
        if corner_key != self.corner_key:
            self.corner_key = corner_key
            if self.rounded_window:
                self.root.attributes("-transparentcolor", corner_key)
            self.root.configure(bg=corner_key if self.rounded_window else bg)
            self.canvas.configure(bg=corner_key if self.rounded_window else bg)
        for name, points, bold in (
            ("project", size + 1, True), ("chat", size - 1, False), ("stats", size + 5, True),
            ("budget", size - 1, False), ("details", size - 2, False),
        ):
            spec = (font, points, "bold" if bold else "normal")
            current = self.fonts.get(name)
            if current is None or current[0] != spec:
                self.fonts[name] = (spec, tkfont.Font(self.root, font=spec))
                self.canvas.itemconfigure(self.labels[name], font=self.fonts[name][1])
                if name in self.context_labels:
                    self.canvas.itemconfigure(self.context_labels[name], font=self.fonts[name][1])

        self.canvas.itemconfigure(self.note_caption, font=self.fonts["budget"][1], fill=muted)
        self.note_editor.configure(
            bg=control, fg=ink, insertbackground=ink, font=(font, size - 1),
            selectbackground=cfg["track_color"], selectforeground=ink,
            highlightbackground=bg, highlightcolor=cfg["accent_color"],
        )
        for widget in (self.btn_cfg, self.btn_close, self.btn_minimize):
            widget.configure(bg=control, fg=ink, disabledforeground=muted, font=(font, size - 1))

        self.render_selected()
        self.queue_backdrop()

    def layout_card(self):
        if not self.fonts or not self.lines:
            return
        margin = 18
        cfg = self.style_cfg
        controls = ((self.btn_close, self.close_item), (self.btn_cfg, self.settings_item),
                    (self.btn_minimize, self.minimize_item))
        header_width = sum(widget.winfo_reqwidth() + 5 for widget, _ in controls)
        min_width = max(314, header_width + 2 * margin + 80)
        requested_width, requested_height = self.manual_size
        preferred_width = max(min_width, requested_width or 0)
        preferred_width = min(preferred_width, max(min_width, self.root.winfo_screenwidth()))
        start = self.resize_origin
        allocated = not start and self.canvas.winfo_ismapped()
        width = self.canvas.winfo_width() if allocated else preferred_width

        y = 16
        label_positions = {}
        model, effort = self.selected_context
        if model.startswith("gpt-"):
            version, _, variant = model[4:].partition("-")
            model = f"GPT-{version} {variant.replace('-', ' ').title()}".strip()
        context = {"budget": model, "details": effort.capitalize() if effort != "xhigh" else "Extra High"}
        for name, gap in (("project", 7), ("chat", 8), ("stats", 22), ("budget", 6), ("details", 0)):
            text, color = self.lines[name]
            item = self.labels[name]
            font = self.fonts[name][1]
            is_project = name == "project"
            available = max(1, width - 2 * margin - (header_width if is_project else 0))
            right = context.get(name)
            if right:
                limit = available // 2 if text else available
                while len(right) > 1 and font.measure(right) > limit:
                    right = shorten(right, len(right) - 1)
                self.canvas.coords(self.context_labels[name], width - margin, y)
                self.canvas.itemconfigure(self.context_labels[name], text=right, fill=cfg["muted_color"], state="normal")
                available -= font.measure(right) + 12
            elif name in self.context_labels:
                self.canvas.itemconfigure(self.context_labels[name], state="hidden")
            if not text:
                self.canvas.itemconfigure(item, state="hidden")
                if right:
                    y += font.metrics("linespace") + gap
                continue
            fit = text
            if not is_project:
                while len(fit) > 1 and font.measure(fit) > available:
                    fit = shorten(text, len(fit) - 1)
            label_positions[name] = y
            self.canvas.coords(item, margin - 1, y)
            self.canvas.itemconfigure(item, text=fit, fill=color, state="normal", width=available if is_project else 0)
            if is_project:
                _, top, _, bottom = self.canvas.bbox(item)
                y += max(bottom - top, self.btn_close.winfo_reqheight()) + gap
            else:
                y += font.metrics("linespace") + gap

        notes_visible = self.note_thread is not None
        note_top = y + 14 + self.fonts["budget"][1].metrics("linespace") + 5
        row_height = self.fonts["budget"][1].metrics("linespace")
        if notes_visible:
            editor_width = max(1, width - 2 * margin - 18)
            rows = self.note_rows(editor_width) if requested_height is None else 3
            min_height = note_top + rows * row_height + 14 + margin
        else:
            min_height = y + margin

        preferred_height = max(min_height, requested_height or 0)
        preferred_height = min(preferred_height, max(min_height, self.root.winfo_screenheight()))
        height = self.canvas.winfo_height() if allocated else preferred_height

        x = width - margin
        for widget, item in controls:
            self.canvas.coords(item, x, 16)
            x -= widget.winfo_reqwidth() + 5
        state = "normal" if notes_visible else "hidden"
        self.canvas.itemconfigure(self.note_caption, state=state)
        self.canvas.coords(self.note_caption, margin - 1, y + 14)
        self.canvas.itemconfigure(self.note_item, state=state, width=max(1, width - 2 * margin),
                                  height=max(1, height - note_top - margin))
        self.canvas.coords(self.note_item, margin, note_top)

        for item, length in zip(self.grip_lines, (9, 5)):
            self.canvas.coords(item, width - 7 - length, height - 7, width - 7, height - 7 - length)
            self.canvas.itemconfigure(item, fill=cfg["muted_color"])

        scale_y = label_positions["stats"] + self.fonts["stats"][1].metrics("linespace") + 8
        self.render_scale(margin + 3, width - margin - 4, scale_y)

        target = (preferred_width, preferred_height)
        if (int(self.canvas.cget("width")), int(self.canvas.cget("height"))) != target:
            if start:
                self.render_backdrop(target)
                left = start.left + start.width - width if "w" in start.edge else start.left
                top = start.top + start.height - height if "n" in start.edge else start.top
                self.root.geometry(f"{width}x{height}+{left}+{top}")
            self.canvas.configure(width=preferred_width, height=preferred_height)

    def selected_session(self) -> SessionLog | None:
        return self.logs.get(self.selected_path)

    def display_names(self, session: SessionLog) -> tuple[str, str]:
        project = resolve_project_label(session.thread_id, session.cwd, self.projects, self.tr("Без проекта"))
        return project, session.title(self.names)

    def render_scale(self, start: int, end: int, y: int):
        session = self.selected_session()
        capacity = session.capacity if session else None
        tokens = session.tokens if session else None
        limit = notification_limit(self.threshold_policy(session), capacity)
        used = min(1, tokens / capacity) if tokens is not None and capacity else 0
        cfg = self.style_cfg
        self.canvas.coords(self.track, start, y, end, y)
        self.canvas.itemconfigure(self.track, fill=cfg["track_color"])
        self.canvas.coords(self.bar, start, y, start + max(1, round((end - start) * used)), y)
        over = tokens is not None and limit is not None and tokens >= limit
        self.canvas.itemconfigure(
            self.bar, fill=cfg["warn_color" if over else "accent_color"],
            state="normal" if used > 0 else "hidden",
        )
        if capacity and limit is not None and limit <= capacity:
            x = start + round((end - start) * limit / capacity)
            self.canvas.coords(self.threshold_mark, x, y - 5, x, y + 5)
            custom = self.threshold_policy(session) is not self.cfg
            self.canvas.itemconfigure(self.threshold_mark, fill=cfg["text_color"], width=4 if custom else 2, state="normal")
        else:
            self.canvas.itemconfigure(self.threshold_mark, state="hidden")

    def render_selected(self):
        session = self.selected_session()
        cfg = self.style_cfg
        ink, muted = cfg["text_color"], cfg["muted_color"]
        self.load_note_for_chat()
        self.update_note_caption()
        if session is None:
            title = self.tr("Ожидание сессии…")
            chat = ""
            note = ""
            if self.desktop_thread:
                title = self.projects[0].get(self.desktop_thread, self.tr("Открытый чат Codex"))
                chat = self.names.get(self.desktop_thread, "") if cfg["show_chat_name"] else ""
                note = self.tr("Ожидание локального журнала")
            elif self.desktop_route is not None:
                title = self.tr("Чат ChatGPT") if self.note_thread else self.tr("Нет открытого чата Codex")
                note = self.tr("Локальный счётчик недоступен")
            self.lines = {
                "project": (title, ink), "chat": (chat, muted),
                "stats": ("—", ink), "budget": (note, muted), "details": ("", muted),
            }
            self.layout_card()
            return

        tokens, capacity = session.tokens, session.capacity
        policy = self.threshold_policy(session)
        limit = notification_limit(policy, capacity)
        over = tokens is not None and limit is not None and tokens >= limit
        project, chat_name = self.display_names(session)
        if tokens is None:
            stats = self.tr("Нет замера контекста")
        elif capacity:
            stats = f"{self.format_tokens(tokens)} / {self.format_tokens(capacity)} ({tokens / capacity:.0%})"
        else:
            stats = self.tr("{count} токенов").format(count=self.format_tokens(tokens))

        if limit is None:
            budget = self.tr("Порог появится после определения окна")
        elif self.threshold_preview and self.threshold_preview[0] == session.key:
            value = f"{policy['limit_percent']}%" if policy["limit_mode"] == "percent" else str(limit)
            budget = self.tr("Порог перехода {count}").format(count=value)
        elif tokens is None:
            budget = self.tr("Порог перехода {count}").format(count=self.format_tokens(limit))
        elif tokens < limit:
            budget = self.tr("До перехода {count}").format(count=self.format_tokens(limit - tokens))
        elif tokens > limit:
            budget = self.tr("Порог превышен на {count}").format(count=self.format_tokens(tokens - limit))
        else:
            budget = self.tr("Достигнут порог перехода")

        details = []
        if session.turn_delta is not None:
            sign = "+" if session.turn_delta >= 0 else "−"
            details.append(self.tr("Последний ход {change}").format(change=sign + self.format_tokens(abs(session.turn_delta))))
        if session.compacted_at:
            try:
                local_time = datetime.fromisoformat(session.compacted_at).astimezone()
                details.append(self.tr("Сжатие {time:%d.%m %H:%M}").format(time=local_time))
            except ValueError:
                details.append(self.tr("Контекст сжат"))
        self.lines = {
            "project": (project, ink),
            "chat": (chat_name if cfg["show_chat_name"] else "", muted),
            "stats": (stats, cfg["warn_color"] if over else ink),
            "budget": (budget, cfg["warn_color"] if over else muted),
            "details": (" · ".join(details), muted),
        }
        self.layout_card()

    def open_settings(self):
        if self.settings is not None:
            self.settings.lift()
            self.settings.focus_set()
            return
        win = self.settings = tk.Toplevel(self.root)
        win.title(self.tr("Настройки виджета Codex"))
        win.attributes("-topmost", True)
        win.resizable(False, False)
        tabs = ttk.Notebook(win)
        tabs.pack(fill="both", expand=True, padx=12, pady=(12, 0))
        general = ttk.Frame(tabs, padding=8)
        appearance = ttk.Frame(tabs, padding=8)
        background_tab = ttk.Frame(tabs, padding=8)
        theme_tools = ttk.Frame(tabs, padding=12)
        tabs.add(general, text=self.tr("Общие"))
        tabs.add(appearance, text=self.tr("Оформление"))
        tabs.add(background_tab, text=self.tr("Фон"))
        tabs.add(theme_tools, text=self.tr("Темы"))
        read_theme, commit_theme = self.build_theme_editor(appearance, background_tab, theme_tools)
        pad = {"padx": 12, "pady": 6}

        def close_settings():
            self.settings = None
            self.preview_image = None
            win.destroy()
            self.apply_style()

        win.protocol("WM_DELETE_WINDOW", close_settings)
        win.bind("<Escape>", lambda _event: close_settings())

        mode_labels = {"tokens": self.tr("Токены"), "percent": self.tr("Проценты окна")}
        scope_labels = {"recent": self.tr("Все недавние чаты"), "selected": self.tr("Открытый чат")}

        tk.Label(general, text=self.tr("Единицы порога")).grid(row=0, column=0, sticky="w", **pad)
        var_mode = tk.StringVar(value=mode_labels[self.cfg["limit_mode"]])
        mode_picker = ttk.Combobox(general, textvariable=var_mode, values=list(mode_labels.values()), state="readonly")
        mode_picker.grid(row=0, column=1, **pad)

        tk.Label(general, text=self.tr("Порог перехода")).grid(row=1, column=0, sticky="w", **pad)
        var_limit = tk.StringVar(value=str(self.cfg["limit"]))
        var_percent = tk.StringVar(value=str(self.cfg["limit_percent"]))
        limit_entry = tk.Entry(general, textvariable=var_limit, width=14)
        limit_entry.grid(row=1, column=1, sticky="e", **pad)

        def show_limit_units(_event=None):
            limit_entry.configure(textvariable=var_percent if var_mode.get() == mode_labels["percent"] else var_limit)

        mode_picker.bind("<<ComboboxSelected>>", show_limit_units)
        show_limit_units()

        tk.Label(general, text=self.tr("Повтор через сколько токенов")).grid(row=2, column=0, sticky="w", **pad)
        var_repeat = tk.StringVar(value=str(self.cfg["repeat_step"]))
        tk.Entry(general, textvariable=var_repeat, width=14).grid(row=2, column=1, sticky="e", **pad)

        tk.Label(general, text=self.tr("Уведомления для")).grid(row=3, column=0, sticky="w", **pad)
        var_scope = tk.StringVar(value=scope_labels[self.cfg["notification_scope"]])
        ttk.Combobox(general, textvariable=var_scope, values=list(scope_labels.values()), state="readonly").grid(row=3, column=1, **pad)

        var_top = tk.BooleanVar(value=self.cfg["topmost"])
        tk.Checkbutton(general, text=self.tr("Поверх всех окон"), variable=var_top).grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        var_name = tk.BooleanVar(value=self.cfg["show_chat_name"])
        tk.Checkbutton(general, text=self.tr("Показывать имя текущего чата"), variable=var_name).grid(row=5, column=0, columnspan=2, sticky="w", **pad)

        var_auto = tk.BooleanVar(value=is_autostart_enabled())
        tk.Checkbutton(general, text=self.tr("Запускать при старте Windows"), variable=var_auto).grid(row=6, column=0, columnspan=2, sticky="w", **pad)

        var_tray = tk.BooleanVar(value=self.cfg["close_to_tray"])
        tk.Checkbutton(general, text=self.tr("Сворачивать в трей при закрытии"), variable=var_tray,
                       state="normal" if self.shell else "disabled").grid(row=7, column=0, columnspan=2, sticky="w", **pad)
        tk.Label(general, text=self.tr("Язык интерфейса")).grid(row=8, column=0, sticky="w", **pad)
        language_picker = ttk.Combobox(general, values=list(LANGUAGES.values()), state="readonly")
        language_picker.current(list(LANGUAGES).index(self.cfg["language"]))
        language_picker.grid(row=8, column=1, **pad)

        general.rowconfigure(9, weight=1)
        updates = ttk.Frame(general)
        updates.grid(row=10, column=0, columnspan=2, sticky="ew", **pad)
        self.build_update_controls(updates)

        def save_and_close():
            try:
                limit = int(var_limit.get())
                percent = int(var_percent.get())
                repeat = int(var_repeat.get())
                if limit < 1 or not 1 <= percent <= 100 or repeat < 1:
                    raise ValueError
            except ValueError:
                messagebox.showerror(self.tr("Настройки"), self.tr("Введите положительные целые числа. Процент порога должен быть от 1 до 100."), parent=win)
                return
            try:
                theme = read_theme()
                commit_theme(theme)
            except (OSError, ValueError) as exc:
                messagebox.showerror(self.tr("Оформление"), self.tr(str(exc)), parent=win)
                return
            self.cfg.update(theme)
            self.cfg["limit"] = limit
            self.cfg["limit_percent"] = percent
            self.cfg["repeat_step"] = repeat
            self.cfg["limit_mode"] = next(key for key, label in mode_labels.items() if label == var_mode.get())
            self.cfg["notification_scope"] = next(key for key, label in scope_labels.items() if label == var_scope.get())
            self.cfg["topmost"] = var_top.get()
            self.cfg["show_chat_name"] = var_name.get()
            self.cfg["close_to_tray"] = var_tray.get()
            self.cfg["language"] = list(LANGUAGES)[language_picker.current()]
            set_autostart(var_auto.get())
            save_cfg(self.cfg)
            close_settings()

        actions = ttk.Frame(win, padding=12)
        actions.pack(fill="x")
        version = "v" + ".".join(map(str, APP_VERSION))
        ttk.Label(actions, text=self.tr("Версия {version}").format(version=version)).pack(side="left")
        ttk.Button(actions, text=self.tr("Отмена"), command=close_settings).pack(side="right")
        ttk.Button(actions, text=self.tr("Сохранить"), command=save_and_close).pack(side="right", padx=(0, 8))

    def build_update_controls(self, parent):
        pending: Queue[GitHubRelease | None] = Queue()
        poll_job = None
        status = ttk.Label(parent, wraplength=310)
        download = ttk.Button(parent)
        actions = ttk.Frame(parent)
        actions.pack(fill="x")

        def show_status(message):
            status.configure(text=message)
            if not status.winfo_manager():
                status.pack(anchor="w", before=actions, pady=(0, 4))

        def worker():
            try:
                pending.put(fetch_latest_release())
            except (OSError, ValueError):
                pending.put(None)

        def poll():
            nonlocal poll_job
            try:
                latest = pending.get_nowait()
            except Empty:
                poll_job = parent.after(100, poll)
                return
            poll_job = None
            check.configure(state="normal")
            if latest is None:
                show_status(self.tr("Не удалось проверить обновления. Попробуйте ещё раз."))
            elif latest.version <= APP_VERSION:
                show_status(self.tr("Обновлений нет."))
            else:
                show_status(self.tr("Доступна версия {version}.").format(version=latest.tag))
                label = self.tr("Скачать {filename}").format(filename=RELEASE_ASSET) if latest.download_url else self.tr("Открыть релиз")
                link = latest.download_url or latest.page_url
                download.configure(text=label, command=lambda: webbrowser.open(link))
                download.pack(anchor="w", before=actions, pady=(0, 6))

        def start_check():
            nonlocal poll_job
            check.configure(state="disabled")
            download.pack_forget()
            show_status(self.tr("Проверяем GitHub…"))
            Thread(target=worker, daemon=True).start()
            poll_job = parent.after(100, poll)

        def cancel_check(event):
            if event.widget is parent and poll_job is not None:
                parent.after_cancel(poll_job)

        check = ttk.Button(actions, text=self.tr("Проверить обновления"), command=start_check)
        check.pack(side="left")
        self.github_icon = tk.PhotoImage(master=parent, data=GITHUB_ICON)
        ttk.Button(actions, text="GitHub", image=self.github_icon, compound="left",
                   command=lambda: webbrowser.open(REPOSITORY_URL)).pack(side="left", padx=(8, 0))
        parent.bind("<Destroy>", cancel_check)

    def build_theme_editor(self, parent, background_tab, theme_tools):
        pad = {"padx": 6, "pady": 4}
        palette_keys = {
            "gradient_start": self.tr("Начало градиента"), "gradient_end": self.tr("Конец градиента"),
            "bg_color": self.tr("Фон карточки"), "control_color": self.tr("Кнопки"),
            "text_color": self.tr("Основной текст"), "muted_color": self.tr("Вторичный текст"),
            "track_color": self.tr("Дорожка шкалы"), "accent_color": self.tr("Заполнение"),
            "warn_color": self.tr("Предупреждение"),
        }
        colors = {key: self.cfg[key] for key in palette_keys}
        custom_palettes = {
            name: value for name, value in json_object(self.cfg["custom_palettes"]).items()
            if name not in PALETTES and isinstance(value, dict) and value.keys() == colors.keys()
        }

        def matching_palette(preferred=""):
            choices = PALETTES | custom_palettes
            if choices.get(preferred) == colors:
                return preferred
            return next((name for name, theme in choices.items() if theme == colors), "")

        def palette_labels():
            labels = {}
            reserved = set(custom_palettes)
            for name in (*PALETTES, ""):
                display = self.tr(name or "Своя палитра")
                while display in reserved:
                    display += " ·"
                reserved.add(display)
                labels[name] = display
            labels.update({name: name for name in custom_palettes})
            return labels

        def palette_values():
            return [display for name, display in palette_labels().items() if name]

        def selected_palette():
            return next((name for name, display in palette_labels().items() if display == palette.get()), "")

        def show_palette(name):
            palette.set(palette_labels()[name])

        swatches = {}
        pending_image = None
        palette = tk.StringVar(value=palette_labels()[matching_palette(self.cfg["palette_name"])])
        family = tk.StringVar(value=self.cfg["font_family"])
        font_size = tk.StringVar(value=str(self.cfg["font_size"]))
        radius = tk.DoubleVar(value=self.cfg["corner_radius"])
        alpha = tk.DoubleVar(value=self.cfg["alpha"])
        image_file = tk.StringVar(value=self.cfg["background_image"])
        dimming = tk.DoubleVar(value=self.cfg["image_dimming"])
        image_zoom = tk.DoubleVar(value=self.cfg["image_zoom"])
        image_x = tk.DoubleVar(value=self.cfg["image_x"])
        image_y = tk.DoubleVar(value=self.cfg["image_y"])
        image_blur = tk.DoubleVar(value=self.cfg["image_blur"])
        card_blur = tk.DoubleVar(value=self.cfg["card_blur"])
        glass_tint = tk.DoubleVar(value=self.cfg["glass_tint"])
        card_opacity = tk.DoubleVar(value=self.cfg["card_opacity"])

        def read_theme():
            try:
                size = int(font_size.get())
            except ValueError:
                size = 0
            if not 8 <= size <= 18:
                raise ValueError("Размер шрифта должен быть от 8 до 18 пт.")
            return {
                **colors,
                "font_family": family.get(),
                "font_size": size,
                "corner_radius": round(radius.get()),
                "alpha": round(alpha.get(), 2),
                "background_image": image_file.get(),
                "image_dimming": round(dimming.get(), 2),
                "image_zoom": round(image_zoom.get(), 2),
                "image_x": round(image_x.get(), 2),
                "image_y": round(image_y.get(), 2),
                "image_blur": round(image_blur.get()),
                "card_blur": round(card_blur.get()),
                "glass_tint": round(glass_tint.get(), 2),
                "card_opacity": round(card_opacity.get(), 2),
                "custom_palettes": custom_palettes,
                "palette_name": selected_palette(),
            }

        def preview(*_args):
            try:
                theme = read_theme()
            except ValueError:
                return
            self.apply_style(theme)

        def update_swatches():
            for key, swatch in swatches.items():
                swatch.configure(bg=colors[key], activebackground=colors[key])

        def choose_palette(_event):
            theme = (PALETTES | custom_palettes).get(selected_palette())
            if theme:
                colors.update(theme)
                update_swatches()
                preview()

        def choose_color(key):
            _, color = colorchooser.askcolor(colors[key], parent=parent.winfo_toplevel(), title=palette_keys[key])
            if color:
                colors[key] = color
                swatches[key].configure(bg=color, activebackground=color)
                show_palette("")
                preview()

        ttk.Label(parent, text=self.tr("Палитра")).grid(row=0, column=0, sticky="w", **pad)
        palette_controls = ttk.Frame(parent)
        palette_controls.grid(row=0, column=1, columnspan=3, sticky="ew", **pad)
        picker = ttk.Combobox(palette_controls, textvariable=palette,
                              values=palette_values(), state="readonly")
        picker.pack(side="left", fill="x", expand=True)
        picker.bind("<<ComboboxSelected>>", choose_palette)

        for index, (key, label) in enumerate(palette_keys.items()):
            row, pair = divmod(index, 2)
            column = pair * 2
            ttk.Label(parent, text=label).grid(row=row + 1, column=column, sticky="w", **pad)
            swatch = tk.Button(parent, width=5, bg=colors[key], activebackground=colors[key],
                               command=lambda k=key: choose_color(k))
            swatch.grid(row=row + 1, column=column + 1, sticky="w", **pad)
            swatches[key] = swatch

        ttk.Separator(parent).grid(row=6, column=0, columnspan=4, sticky="ew", pady=6)
        ttk.Label(parent, text=self.tr("Шрифт")).grid(row=7, column=0, sticky="w", **pad)
        families = sorted(set(tkfont.families(self.root)) | {family.get()}, key=str.casefold)
        font_picker = ttk.Combobox(parent, textvariable=family, values=families, state="readonly")
        font_picker.grid(row=7, column=1, columnspan=3, sticky="ew", **pad)
        ttk.Label(parent, text=self.tr("Размер, пт")).grid(row=8, column=0, sticky="w", **pad)
        ttk.Spinbox(parent, textvariable=font_size, from_=8, to=18, width=6).grid(row=8, column=1, sticky="w", **pad)

        def add_slider(container, row, label, var, start, end, format_value, step=0.01):
            ttk.Label(container, text=label).grid(row=row, column=0, sticky="w", **pad)
            slider = ttk.Scale(container, variable=var, from_=start, to=end, takefocus=True)
            slider.grid(row=row, column=1, columnspan=2, sticky="ew", **pad)

            def nudge(steps):
                if steps and not slider.instate(("disabled",)):
                    position = round((var.get() - start) / step) + steps
                    value = min(end, max(start, round(start + position * step, 6)))
                    if value != var.get():
                        var.set(value)
                return "break"

            wheel_delta = 0

            def on_wheel(event):
                nonlocal wheel_delta
                if slider.instate(("disabled",)):
                    wheel_delta = 0
                    return "break"
                if wheel_delta * event.delta < 0:
                    wheel_delta = 0
                wheel_delta += event.delta
                steps = int(wheel_delta / 120)
                wheel_delta -= steps * 120
                slider.focus_set()
                return nudge(steps)

            slider.bind("<Button-1>", lambda _event: slider.focus_set(), add="+")
            slider.bind("<MouseWheel>", on_wheel)
            slider.bind("<Left>", lambda _event: nudge(-1))
            slider.bind("<Right>", lambda _event: nudge(1))
            if sys.platform.startswith("linux"):
                slider.bind("<Button-4>", lambda _event: nudge(1))
                slider.bind("<Button-5>", lambda _event: nudge(-1))

            value_label = ttk.Label(container, text=format_value(var.get()), width=7)
            value_label.grid(row=row, column=3, sticky="w", **pad)
            var.trace_add("write", lambda *_args: value_label.configure(text=format_value(var.get())))
            return slider

        percent = lambda value: f"{value:.0%}"
        pixels = lambda value: f"{round(value)} px"
        add_slider(parent, 9, self.tr("Радиус углов"), radius, 0, 32, pixels, step=1)
        add_slider(parent, 10, self.tr("Непрозрачность окна"), alpha, 0.25, 1, percent)
        add_slider(parent, 11, self.tr("Непрозрачность карточки"), card_opacity, 0, 1, percent)
        add_slider(parent, 12, self.tr("Матовое стекло"), card_blur, 0, 32, pixels, step=1)
        add_slider(parent, 13, self.tr("Непрозрачность градиента или картинки"), glass_tint, 0, 1, percent)

        background_tab.columnconfigure(1, weight=1)
        background_tab.columnconfigure(2, weight=1)
        def offset_percent(value):
            offset = round(200 * value - 100)
            return f"{offset:+d}%" if offset else "0%"

        background_controls = [
            add_slider(background_tab, 3, self.tr("Масштаб"), image_zoom, 1, 3, percent),
            add_slider(background_tab, 4, self.tr("Сдвиг по горизонтали"), image_x, 0, 1, offset_percent),
            add_slider(background_tab, 5, self.tr("Сдвиг по вертикали"), image_y, 0, 1, offset_percent),
            add_slider(background_tab, 6, self.tr("Размытие"), image_blur, 0, 24, pixels, step=1),
            add_slider(background_tab, 7, self.tr("Затемнение картинки"), dimming, 0, 1, percent),
        ]

        def image_label():
            filename = image_file.get()
            if not filename:
                return self.tr("Градиент")
            if pending_image and filename == str(pending_image[0]):
                return self.tr("Картинка из файла темы")
            name = shorten(Path(filename).name, 40)
            return name if Path(filename).is_file() else self.tr("{name} · файл отсутствует").format(name=name)

        image_caption = ttk.Label(background_tab, text=image_label())
        image_caption.grid(row=0, column=1, columnspan=3, sticky="w", **pad)
        ttk.Label(background_tab, text=self.tr("Фон виджета")).grid(row=0, column=0, sticky="w", **pad)

        def choose_image():
            filename = filedialog.askopenfilename(
                parent=parent.winfo_toplevel(), title=self.tr("Выберите картинку для фона"),
                filetypes=[(self.tr("Картинки"), "*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff")],
            )
            if not filename:
                return
            try:
                self.background(filename)
            except ValueError as exc:
                messagebox.showerror(self.tr("Фон виджета"), self.tr(str(exc)), parent=parent.winfo_toplevel())
                return
            if not image_file.get() and card_opacity.get() == 1:
                card_opacity.set(0.25)
            image_file.set(filename)

        def reset_framing():
            image_zoom.set(1)
            image_x.set(0.5)
            image_y.set(0.5)

        def update_image_controls():
            image_caption.configure(text=image_label())
            state = "normal" if image_file.get() else "disabled"
            clear_image.configure(state=state)
            reset_image.configure(state=state)
            for slider in background_controls:
                slider.configure(state=state)

        def update_image(*_args):
            update_image_controls()
            preview()

        ttk.Button(background_tab, text=self.tr("Выбрать картинку…"), command=choose_image).grid(
            row=1, column=0, columnspan=2, sticky="w", **pad,
        )
        clear_image = ttk.Button(background_tab, text=self.tr("Вернуть градиент"), command=lambda: image_file.set(""))
        clear_image.grid(row=1, column=2, columnspan=2, sticky="w", **pad)
        reset_image = ttk.Button(background_tab, text=self.tr("Сбросить кадрирование"), command=reset_framing)
        reset_image.grid(row=8, column=0, columnspan=3, sticky="w", **pad)
        update_image_controls()
        image_file.trace_add("write", update_image)

        for var in (family, font_size, radius, alpha, dimming, card_opacity, image_zoom, image_x, image_y, image_blur, card_blur, glass_tint):
            var.trace_add("write", preview)

        dialog = parent.winfo_toplevel()
        status = ttk.Label(theme_tools, wraplength=355)
        status.grid(row=3, column=0, sticky="w", pady=(8, 0))

        def save_palette():
            prompt = simpledialog.askstring(self.tr("Сохранить палитру"), self.tr("Название палитры"), parent=dialog)
            name = prompt.strip() if prompt else ""
            if not name:
                return
            if len(name) > 60 or name in PALETTES or name in ("Своя палитра", self.tr("Своя палитра")):
                messagebox.showerror(self.tr("Палитра"), self.tr("Выберите свободное название длиной до 60 символов."), parent=dialog)
                return
            if name in custom_palettes and not messagebox.askyesno(
                self.tr("Палитра"), self.tr("Обновить палитру «{name}»?").format(name=name), parent=dialog,
            ):
                return
            custom_palettes[name] = dict(colors)
            picker.configure(values=palette_values())
            show_palette(name)

        def delete_palette():
            name = selected_palette()
            if name in PALETTES or name not in custom_palettes:
                return
            del custom_palettes[name]
            picker.configure(values=palette_values())
            show_palette(matching_palette())

        def update_palette_buttons(*_args):
            remove_palette.configure(state="normal" if selected_palette() in custom_palettes else "disabled")

        ttk.Button(palette_controls, text="+", width=3, command=save_palette).pack(side="left", padx=(4, 0))
        remove_palette = ttk.Button(palette_controls, text="−", width=3, command=delete_palette)
        remove_palette.pack(side="left", padx=(3, 0))
        palette.trace_add("write", update_palette_buttons)
        update_palette_buttons()

        def export_theme():
            try:
                theme = read_theme()
                image = self.background(theme["background_image"])
                document = {
                    "format": THEME_FORMAT, "version": 1,
                    "theme": {key: theme[key] for key in THEME_KEYS},
                }
                if image is not None:
                    document["image_png"] = base64.b64encode(background_png(image)).decode("ascii")
            except ValueError as exc:
                messagebox.showerror(self.tr("Экспорт темы"), self.tr(str(exc)), parent=dialog)
                return
            filename = filedialog.asksaveasfilename(
                parent=dialog, title=self.tr("Экспорт темы"), defaultextension=".json",
                initialfile="codex-widget-theme.json", filetypes=[(self.tr("Тема JSON"), "*.json")],
            )
            if filename:
                try:
                    write_json(Path(filename), document)
                    status.configure(text=self.tr("Тема сохранена в {name}.").format(name=Path(filename).name))
                except OSError as exc:
                    messagebox.showerror(self.tr("Экспорт темы"), self.tr(str(exc)), parent=dialog)

        def import_theme():
            nonlocal pending_image
            filename = filedialog.askopenfilename(
                parent=dialog, title=self.tr("Импорт темы"), filetypes=[(self.tr("Тема JSON"), "*.json")],
            )
            if not filename:
                return
            try:
                theme, png = read_theme_file(Path(filename), self.cfg["language"])
                image = load_background_image(None, png) if png is not None else None
            except (OSError, ValueError) as exc:
                messagebox.showerror(self.tr("Импорт темы"), self.tr(str(exc)), parent=dialog)
                return
            pending_image = None
            self.preview_image = None
            if image is not None:
                png = background_png(image)
                target = CODEX_DIR / "widget-backgrounds" / (hashlib.sha256(png).hexdigest() + ".png")
                pending_image = (target, png)
                self.preview_image = (str(target), image)
            colors.update({key: theme[key] for key in palette_keys})
            update_swatches()
            show_palette(matching_palette())
            imported_font = theme["font_family"]
            font_picker.configure(values=sorted(set(families) | {imported_font}, key=str.casefold))
            family.set(imported_font)
            font_size.set(str(theme["font_size"]))
            radius.set(theme["corner_radius"])
            alpha.set(theme["alpha"])
            dimming.set(theme["image_dimming"])
            image_zoom.set(theme["image_zoom"])
            image_x.set(theme["image_x"])
            image_y.set(theme["image_y"])
            image_blur.set(theme["image_blur"])
            card_blur.set(theme["card_blur"])
            glass_tint.set(theme["glass_tint"])
            card_opacity.set(theme["card_opacity"])
            image_file.set(str(pending_image[0]) if pending_image else "")
            app_status = self.tr("Тема загружена в предпросмотр. Нажмите «Сохранить», чтобы применить её.")
            status.configure(text=app_status)

        def commit_theme(theme: dict):
            if pending_image is None or theme["background_image"] != str(pending_image[0]):
                return
            target, png = pending_image
            if target.is_file():
                return
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = None
            try:
                with NamedTemporaryFile(dir=target.parent, delete=False) as f:
                    temporary = Path(f.name)
                    f.write(png)
                temporary.replace(target)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

        for row, title, action in (
            (0, self.tr("Экспортировать тему в JSON…"), export_theme),
            (1, self.tr("Импортировать тему из JSON…"), import_theme),
        ):
            ttk.Button(theme_tools, text=title, command=action).grid(row=row, column=0, sticky="w", pady=4)
        return read_theme, commit_theme

    def update_desktop_route(self) -> bool:
        path = DESKTOP_STATE_PATH
        stamp = tuple(file_stamp(file) for file in (path, path.with_name(path.name + "-wal")))
        if stamp == self.desktop_stamp:
            return False
        try:
            route = load_desktop_route(path) if stamp[0] is not None else None
        except (sqlite3.Error, ValueError):
            return False
        self.desktop_stamp = stamp
        if route == self.desktop_route:
            return False
        thread_id = local_thread_id(route)
        if thread_id != self.desktop_thread:
            self.desktop_rollouts = None
        self.desktop_route, self.desktop_thread = route, thread_id
        return True

    def poll_desktop_route(self):
        try:
            if self.update_desktop_route():
                self.refresh_logs()
                self.refresh_metadata()
                self.render_selected()
                self.check_notifications()
        finally:
            self.root.after(DESKTOP_POLL_MS, self.poll_desktop_route)

    def find_desktop_rollouts(self, discovered: list[Path] | None) -> set[Path]:
        thread_id = self.desktop_thread
        if thread_id is None:
            return set()

        pattern = f"*{thread_id}*.jsonl"
        if discovered is not None or not self.desktop_rollouts:
            paths = discovered if discovered is not None else SESSIONS_DIR.rglob(pattern)
            candidates = {path for path in paths if rollout_thread_id(path) == thread_id}
        else:
            candidates = set(self.desktop_rollouts)
            # Catch a new segment in an already known directory between full scans.
            for folder in {path.parent for path in candidates}:
                candidates.update(path for path in folder.glob(pattern) if rollout_thread_id(path) == thread_id)

        candidates = {path for path in candidates if path.is_file()}
        if not candidates:
            candidates = {path for path in ARCHIVED_SESSIONS_DIR.rglob(pattern) if rollout_thread_id(path) == thread_id}
        self.desktop_rollouts = candidates
        return candidates

    def refresh_metadata(self):
        db = DESKTOP_STATE_PATH
        stamp = tuple(file_stamp(path) for path in (db, db.with_name(db.name + "-wal"), GLOBAL_STATE_PATH))
        if stamp != self.projects_stamp:
            self.projects = load_projects()
            self.projects_stamp = stamp

        paths = [INDEX_PATH]
        for db in state_databases():
            paths.extend((db, db.with_name(db.name + "-wal")))
        stamp = tuple((path, file_stamp(path)) for path in paths)
        if stamp != self.names_stamp:
            self.names = load_thread_names()
            self.names_stamp = stamp

    def read_session_log(self, path: Path, stamp: tuple) -> SessionLog:
        session = self.logs.get(path)
        previous = session.stamp if session else None
        if session is None or previous and (
            stamp[:2] != previous[:2] or stamp[2] < previous[2]
            or stamp[2] == previous[2] and stamp[3] != previous[3]
        ):
            session = SessionLog(path)
        if stamp != session.stamp:
            try:
                session.read_new_lines(stamp)
            except OSError:
                pass
        return session

    def refresh_logs(self):
        cutoff = (time.time() - ACTIVE_SECONDS) * 1_000_000_000
        discovered = None
        if time.monotonic() >= self.next_discovery:
            discovered = list(SESSIONS_DIR.rglob("*.jsonl"))
            self.next_discovery = time.monotonic() + 10

        scanned = discovered if discovered is not None else self.recent_paths
        recent = {path: stamp for path in scanned if (stamp := file_stamp(path)) and stamp[3] >= cutoff}
        desktop = {}
        for path in self.find_desktop_rollouts(discovered):
            stamp = recent.get(path) or file_stamp(path)
            if stamp:
                desktop[path] = stamp
                if stamp[3] >= cutoff and path.is_relative_to(SESSIONS_DIR):
                    recent[path] = stamp

        self.recent_paths = set(recent)
        logs = {path: self.read_session_log(path, stamp) for path, stamp in recent.items()}
        stamps = dict(recent)
        for path, stamp in sorted(desktop.items(), key=lambda item: rollout_order(*item), reverse=True):
            session = logs.get(path)
            if session is None:
                logs[path] = session = self.read_session_log(path, stamp)
                stamps[path] = stamp
            if session.tokens is not None:
                break

        # Select one measurement per chat. A new segment without measurements
        # can briefly coexist with the last usable segment.
        by_thread = {}
        for session in logs.values():
            previous = by_thread.get(session.key)
            rank = (session.tokens is not None, rollout_order(session.path, stamps[session.path]))
            if previous is None or rank > (
                previous.tokens is not None, rollout_order(previous.path, stamps[previous.path])
            ):
                by_thread[session.key] = session

        self.logs = logs
        self.thread_sessions = by_thread
        if self.desktop_route is not None:
            selected = by_thread.get(self.desktop_thread)
        elif recent:
            latest = max(recent, key=lambda path: recent[path][3])
            selected = by_thread.get(logs[latest].key)
        else:
            selected = None
        self.selected_path = selected.path if selected else None
        # A newer segment can already have a model before its first token measurement.
        latest_context = max(
            (log for log in logs.values() if selected and log.key == selected.key and log.turn_context),
            key=lambda log: rollout_order(log.path, stamps[log.path]), default=None,
        )
        self.selected_context = latest_context.turn_context if latest_context else ("", "")
        if self.threshold_focus and (not selected or selected.key != self.threshold_focus):
            self.threshold_focus = None
            self.commit_threshold()

    def check_notifications(self):
        scope = self.cfg["notification_scope"]
        for session in self.thread_sessions.values():
            if scope == "selected":
                if session.path != self.selected_path:
                    continue
            elif session.path not in self.recent_paths:
                continue
            tokens, capacity = session.tokens, session.capacity
            if self.threshold_preview and self.threshold_preview[0] == session.key:
                continue
            policy = self.threshold_policy(session)
            limit = notification_limit(policy, capacity)
            if tokens is None or limit is None or tokens < limit:
                continue
            mode = policy["limit_mode"]
            level = policy["limit_percent"] if mode == "percent" else policy["limit"]
            policy_key = f"{mode}:{level}"
            previous = json_object(self.notifications.get(session.key))
            previous_tokens = previous.get("tokens")
            if (previous.get("policy") == policy_key and type(previous_tokens) is int
                    and tokens < previous_tokens + self.cfg["repeat_step"]):
                continue
            project, chat_name = self.display_names(session)
            stats = self.format_tokens(tokens)
            if capacity:
                stats += f" / {self.format_tokens(capacity)} ({tokens / capacity:.0%})"
            try:
                send_toast(self.tr("Codex: пора в новый чат"), f"{shorten(project, 34)} · {shorten(chat_name, 42)}\n{stats}")
            except OSError:
                continue
            self.notifications.pop(session.key, None)
            self.notifications[session.key] = {"policy": policy_key, "tokens": tokens}
            self.notifications_dirty = True
        if self.notifications_dirty:
            while len(self.notifications) > 256:
                self.notifications.pop(next(iter(self.notifications)))
            try:
                write_json(NOTIFICATIONS_PATH, self.notifications)
            except OSError:
                return
            self.notifications_dirty = False

    def tick(self):
        try:
            self.refresh_logs()
            if self.logs or self.desktop_thread:
                self.refresh_metadata()
            self.render_selected()
            self.check_notifications()
        finally:
            self.root.after(POLL_MS, self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    CodexWidget().run()
