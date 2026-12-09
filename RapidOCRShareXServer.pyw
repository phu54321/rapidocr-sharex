from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
from time import perf_counter
from PIL import Image, ImageDraw
import pystray
import pyperclip
import logging

HOST = "127.0.0.1"
PORT = 18765

engine = None
server = None
status = "Starting"
last_text = ""
last_elapsed = 0.0

logging.basicConfig(
    filename="ocr_server.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)


# ── Tray icon ──────────────────────────────

def create_icon(color="#22c55e"):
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


def set_status(text, color):
    global status
    status = text
    tray.icon = create_icon(color)
    tray.title = f"RapidOCR - {text}"
    tray.update_menu()


# ── HTTP server ────────────────────────────

class Handler(BaseHTTPRequestHandler):

    def do_POST(self):
        global last_text, last_elapsed

        if self.path != "/ocr":
            self.send_error(404)
            return

        try:
            size = int(self.headers["Content-Length"])

            if not 0 < size <= 32 * 1024 * 1024:
                self.send_error(413)
                return

            image = self.rfile.read(size)
            set_status("Processing", "#f59e0b")

            start = perf_counter()
            result = engine(image, use_cls=False)
            text = "\n".join(result.txts or [])

            if text:
                pyperclip.copy(text)

            last_text = text
            last_elapsed = perf_counter() - start

            body = text.encode("utf-8")

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/plain; charset=utf-8"
            )
            self.send_header(
                "Content-Length", str(len(body))
            )
            self.end_headers()
            self.wfile.write(body)

            set_status("Ready", "#22c55e")
            logging.info("OCR %.3fs", last_elapsed)

        except Exception:
            logging.exception("OCR failed")
            set_status("Error", "#ef4444")
            self.send_error(500)

    def log_message(self, *args):
        pass


def start_server():
    global engine, server

    try:
        # Lazy import: 트레이부터 표시
        from rapidocr import (
            RapidOCR, LangRec, OCRVersion, ModelType, EngineType
        )

        engine = RapidOCR(
            params={
                "Rec.lang_type": LangRec.KOREAN,
                "Rec.ocr_version": OCRVersion.PPOCRV5,
                "Rec.model_type": ModelType.MOBILE,
                # OpenVINO: onnxruntime 대비 ~2.5x 빠름 (CPU)
                "Det.engine_type": EngineType.OPENVINO,
                "Rec.engine_type": EngineType.OPENVINO,
            }
        )
        # Warm-up inference
        img = Image.new("RGB", (320, 80), "white")
        ImageDraw.Draw(img).text(
            (10, 20), "OCR Warmup 123",
            fill="black", font_size=24
        )
        engine(img, use_cls=False)

        server = HTTPServer((HOST, PORT), Handler)
        set_status("Ready", "#22c55e")

        server.serve_forever()

    except Exception:
        logging.exception("Server failed")
        set_status("Server error", "#ef4444")


# ── Tray menu ──────────────────────────────

def copy_last(icon, item):
    if last_text:
        pyperclip.copy(last_text)


def exit_app(icon, item):
    icon.stop()


def setup(icon):
    icon.visible = True
    Thread(target=start_server, daemon=True).start()


tray = pystray.Icon(
    "RapidOCR",
    create_icon("#94a3b8"),
    "RapidOCR - Starting",
    menu=pystray.Menu(
        pystray.MenuItem(
            lambda _: f"Status: {status}",
            None, enabled=False
        ),
        pystray.MenuItem(
            lambda _: f"Last OCR: {last_elapsed:.3f}s",
            None, enabled=False
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            "Copy last result",
            copy_last,
            enabled=lambda _: bool(last_text),
            default=True
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit", exit_app)
    )
)

# ── Singleton ──────────────────────────────

MUTEX_NAME = "Local\\RapidOCRShareXServer_Singleton"
ERROR_ALREADY_EXISTS = 183
_mutex = None


def acquire_singleton():
    """이미 실행 중이면 False 반환. 핸들은 프로세스 종료 시 자동 해제."""
    global _mutex
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = (
        wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR
    )
    kernel32.CreateMutexW.restype = wintypes.HANDLE

    _mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


# ── Power throttling ───────────────────────

def disable_power_throttling():
    """
    Windows 11은 창 없는 트레이 프로세스에 EcoQoS를 걸어
    CPU를 ~1코어 수준으로 제한한다 (OCR 0.14s → 1.4s+).
    프로세스 단위로 명시적으로 해제한다.
    """
    import ctypes
    from ctypes import wintypes

    class PROCESS_POWER_THROTTLING_STATE(ctypes.Structure):
        _fields_ = [
            ("Version", wintypes.ULONG),
            ("ControlMask", wintypes.ULONG),
            ("StateMask", wintypes.ULONG),
        ]

    ProcessPowerThrottling = 4
    THROTTLING_EXECUTION_SPEED = 0x1

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetProcessInformation.argtypes = (
        wintypes.HANDLE, ctypes.c_int,
        ctypes.c_void_p, wintypes.DWORD
    )
    kernel32.SetProcessInformation.restype = wintypes.BOOL

    # ControlMask에 포함 + StateMask에서 제외 = 스로틀링 OFF
    state = PROCESS_POWER_THROTTLING_STATE(
        1, THROTTLING_EXECUTION_SPEED, 0
    )
    ok = kernel32.SetProcessInformation(
        kernel32.GetCurrentProcess(), ProcessPowerThrottling,
        ctypes.byref(state), ctypes.sizeof(state)
    )
    if not ok:
        logging.warning(
            "Failed to disable power throttling (error %d)",
            ctypes.get_last_error()
        )


if __name__ == "__main__":
    if not acquire_singleton():
        logging.info("Already running, exiting")
        raise SystemExit(0)
    disable_power_throttling()
    tray.run(setup=setup)
