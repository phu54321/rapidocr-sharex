"""
RapidOCR 엔진 생성, 예열, 언어 교체.
"""

from PIL import Image, ImageDraw


class OcrEngine:

    def __init__(self):
        self._engine = None
        self.language = None

    @property
    def ready(self):
        return self._engine is not None

    def load(self, language):
        """
        language용 엔진을 새로 만들고 예열한 뒤 교체한다.
        만드는 동안은 기존 엔진으로 요청을 계속 처리한다.
        실패하면 예외를 던지고 기존 엔진을 그대로 둔다.
        """
        from rapidocr import EngineType, RapidOCR

        engine = RapidOCR(
            params={
                # OpenVINO: onnxruntime 대비 ~2.5x 빠름 (AMD CPU 포함)
                "Det.engine_type": EngineType.OPENVINO,
                "Rec.engine_type": EngineType.OPENVINO,
                **language.rec_params(),
            }
        )
        _warm_up(engine)

        self._engine = engine
        self.language = language

    def recognize(self, image):
        """이미지(bytes 등) → 인식된 줄을 \\n으로 연결한 텍스트."""
        result = self._engine(image, use_cls=False)
        return "\n".join(result.txts or [])


def _warm_up(engine):
    img = Image.new("RGB", (320, 80), "white")
    ImageDraw.Draw(img).text(
        (10, 20), "OCR Warmup 123",
        fill="black", font_size=24
    )
    engine(img, use_cls=False)
