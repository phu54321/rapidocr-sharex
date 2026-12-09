"""
앱 상태와 진입점: 트레이 + OCR 엔진 + HTTP 서버를 묶는다.
"""

import logging
from threading import Lock, Thread
from time import perf_counter

import pyperclip

from . import tray as tray_ui
from .config import LOG_PATH, Config
from .model_selection import get_language
from .ocr_engine import OcrEngine
from .server import create_server
from .win32 import acquire_singleton, disable_power_throttling


class App:

    def __init__(self):
        self.config = Config.load()
        self.engine = OcrEngine()
        self.tray = tray_ui.create_tray(self)

        self.status = "Starting"
        self.loading = True
        self.last_text = ""
        self.last_elapsed = 0.0
        self._load_lock = Lock()

    # ── 상태 표시 ──

    @property
    def language_name(self):
        lang = self.engine.language
        return lang.name if lang else "-"

    def set_status(self, text, color):
        self.status = text
        self.tray.icon = tray_ui.create_icon(color)
        self.tray.title = f"RapidOCR - {text}"
        self.tray.update_menu()

    def set_idle_status(self):
        if self.loading:
            self.set_status("Loading", tray_ui.COLOR_LOADING)
        else:
            self.set_status("Ready", tray_ui.COLOR_READY)

    # ── OCR ──

    def ocr(self, image):
        """HTTP 요청 처리 (server.py에서 호출)."""
        self.set_status("Processing", tray_ui.COLOR_BUSY)

        start = perf_counter()
        text = self.engine.recognize(image)

        if text:
            pyperclip.copy(text)

        self.last_text = text
        self.last_elapsed = perf_counter() - start
        logging.info("OCR %.3fs", self.last_elapsed)

        self.set_idle_status()
        return text

    def on_ocr_error(self):
        self.set_status("Error", tray_ui.COLOR_ERROR)

    # ── 언어 ──

    def load_language(self, code):
        """
        code 언어로 엔진을 (다시) 로드. 블로킹.
        실패하면 기존 언어를 유지한다.
        """
        with self._load_lock:
            self.loading = True
            self.set_status("Loading", tray_ui.COLOR_LOADING)

            try:
                language = get_language(code)
                start = perf_counter()
                self.engine.load(language)
                logging.info(
                    "Loaded %s (%s %s) in %.1fs",
                    language.code, language.ocr_version,
                    language.model_type, perf_counter() - start
                )

                self.config.language = language.code
                self.config.save()
                ok = True

            except Exception:
                logging.exception("Failed to load language %s", code)
                ok = False

            finally:
                self.loading = False

            if ok:
                self.set_idle_status()
            else:
                self.set_status("Error", tray_ui.COLOR_ERROR)
            return ok

    def set_language(self, code):
        """트레이 메뉴에서 호출. 백그라운드에서 로드."""
        if code == self.config.language or self.loading:
            return
        Thread(
            target=self.load_language, args=(code,), daemon=True
        ).start()

    # ── 트레이 메뉴 동작 ──

    def copy_last(self):
        if self.last_text:
            pyperclip.copy(self.last_text)

    def exit(self):
        self.tray.stop()

    # ── 실행 ──

    def _start_server(self):
        try:
            if not self.load_language(self.config.language):
                return
            server = create_server(self)
            server.serve_forever()

        except Exception:
            logging.exception("Server failed")
            self.set_status("Server error", tray_ui.COLOR_ERROR)

    def run(self):
        def setup(icon):
            icon.visible = True
            Thread(target=self._start_server, daemon=True).start()

        self.tray.run(setup=setup)


def main():
    logging.basicConfig(
        filename=LOG_PATH,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    if not acquire_singleton():
        logging.info("Already running, exiting")
        raise SystemExit(0)

    disable_power_throttling()
    App().run()
