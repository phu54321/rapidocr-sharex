"""
트레이 아이콘과 메뉴. UI 문구는 영어 고정.
"""

import pystray
from PIL import Image, ImageDraw

from .model_selection import list_languages

COLOR_LOADING = "#94a3b8"
COLOR_READY = "#22c55e"
COLOR_BUSY = "#f59e0b"
COLOR_ERROR = "#ef4444"


def create_icon(color):
    img = Image.new("RGBA", (64, 64))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle(
        (2, 2, 62, 62), radius=12, fill="#2563eb"
    )

    for x, y, dx, dy in [
        (12, 12, 1, 1),
        (52, 12, -1, 1),
        (12, 52, 1, -1),
        (52, 52, -1, -1)
    ]:
        d.line(
            [(x + dx * 12, y), (x, y),
             (x, y + dy * 12)],
            fill="white", width=4
        )

    d.text(
        (32, 31), "OCR",
        anchor="mm", fill="white", font_size=16
    )

    d.ellipse(
        (44, 44, 62, 62),
        fill=color, outline="#2563eb", width=2
    )

    return img


def create_tray(app):
    return pystray.Icon(
        "RapidOCR",
        create_icon(COLOR_LOADING),
        "RapidOCR - Starting",
        menu=pystray.Menu(
            pystray.MenuItem(
                lambda _: f"Status: {app.status}",
                None, enabled=False
            ),
            pystray.MenuItem(
                lambda _: f"Last OCR: {app.last_elapsed:.3f}s",
                None, enabled=False
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Copy last result",
                lambda: app.copy_last(),
                enabled=lambda _: bool(app.last_text),
                default=True
            ),
            pystray.MenuItem(
                lambda _: f"Language: {app.language_name}",
                # 언어 목록은 rapidocr를 읽은 뒤에야 만들 수 있어서
                # 메뉴를 열 때마다 생성
                pystray.Menu(lambda: _language_items(app)),
                enabled=lambda _: app.engine.ready
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", lambda: app.exit())
        )
    )


def _language_items(app):
    return [_language_item(app, lang) for lang in list_languages()]


def _language_item(app, lang):
    # pystray는 기본값 인자까지 개수로 세므로 클로저로 code를 묶는다
    return pystray.MenuItem(
        lang.name,
        lambda: app.set_language(lang.code),
        checked=lambda _: app.config.language == lang.code,
        enabled=lambda _: not app.loading,
        radio=True
    )
