"""
앱 경로와 사용자 설정(RapidOCRShareXServer.json).
"""

import json
import logging
import os
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from .model_selection import DEFAULT_LANGUAGE

# PyInstaller 빌드면 exe 옆, 소스 실행이면 저장소 루트
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).resolve().parent.parent

CONFIG_PATH = APP_DIR / "RapidOCRShareXServer.json"
LOG_PATH = APP_DIR / "ocr_server.log"


@dataclass
class Config:
    language: str = DEFAULT_LANGUAGE

    @classmethod
    def load(cls):
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except Exception:
            logging.exception("Failed to read %s, using defaults", CONFIG_PATH)
            return cls()

        # 모르는 키는 무시
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def save(self):
        # 임시 파일에 쓰고 교체: 저장 도중 꺼져도 파일이 깨지지 않게
        tmp = CONFIG_PATH.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(asdict(self), indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        os.replace(tmp, CONFIG_PATH)
