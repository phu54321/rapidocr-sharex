"""
ShareX가 이미지를 보내는 HTTP 엔드포인트 (POST /ocr).
"""

import logging
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORT = 18765
MAX_IMAGE_SIZE = 32 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):

    def do_POST(self):
        app = self.server.app

        if self.path != "/ocr":
            self.send_error(404)
            return

        try:
            size = int(self.headers["Content-Length"])

            if not 0 < size <= MAX_IMAGE_SIZE:
                self.send_error(413)
                return

            image = self.rfile.read(size)
            text = app.ocr(image)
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

        except Exception:
            logging.exception("OCR failed")
            app.on_ocr_error()
            self.send_error(500)

    def log_message(self, *args):
        pass


def create_server(app):
    server = HTTPServer((HOST, PORT), Handler)
    server.app = app
    return server
