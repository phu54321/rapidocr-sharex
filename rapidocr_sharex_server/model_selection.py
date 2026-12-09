"""
OCR 언어 목록과 언어별 모델 선택.

rapidocr의 모델 목록에서 인식(rec) 모델이 있는 언어를 읽어온다.
PP-OCRv6이 지원하는 언어는 v6을, 아니면 v5를 쓴다.
"""

from dataclasses import dataclass
from functools import cache

DEFAULT_LANGUAGE = "korean"

# (OCR 버전, 모델 크기). 앞에 있을수록 우선.
# rapidocr import가 무거워서 enum 대신 값 문자열로 둔다.
MODEL_CANDIDATES = [
    ("PP-OCRv6", "small"),
    ("PP-OCRv5", "mobile"),
]


@dataclass(frozen=True)
class Language:
    code: str          # rapidocr lang_type (예: "korean", "de")
    name: str          # 메뉴에 표시할 영어 이름
    ocr_version: str
    model_type: str

    def rec_params(self):
        """RapidOCR(params=...)에 넣을 인식 모델 설정."""
        from rapidocr import ModelType, OCRVersion

        return {
            "Rec.lang_type": self.code,
            "Rec.ocr_version": OCRVersion(self.ocr_version),
            "Rec.model_type": ModelType(self.model_type),
        }


@cache
def list_languages():
    """지원 언어 목록 (이름순). rapidocr를 import하므로 처음 호출은 느리다."""
    from rapidocr import ModelType, OCRVersion
    from rapidocr.utils.model_resolver import (
        LANG_MAPPING, list_supported_langs
    )
    from rapidocr.utils.typings import TaskType

    languages = []
    seen_names = set()

    for version, model_type in MODEL_CANDIDATES:
        codes = list_supported_langs(
            TaskType.REC, OCRVersion(version), ModelType(model_type)
        )
        for code in codes:
            name = LANG_MAPPING.get(code, {}).get("en", code)

            # 같은 언어의 별칭(fr/french 등)이나
            # 상위 버전에서 이미 고른 언어는 건너뜀
            if name in seen_names:
                continue
            seen_names.add(name)

            languages.append(Language(code, name, version, model_type))

    return sorted(languages, key=lambda lang: lang.name)


def get_language(code):
    """code에 해당하는 Language. 없으면 기본 언어."""
    languages = {lang.code: lang for lang in list_languages()}
    return languages.get(code) or languages[DEFAULT_LANGUAGE]
