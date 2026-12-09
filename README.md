# RapidOCR ShareX Server

**한국어** | [English](README.en.md)

ShareX로 캡처한 이미지를 로컬에서 바로 OCR 하는 트레이 상주 서버입니다.
[RapidOCR](https://github.com/RapidAI/RapidOCR)와 OpenVINO를 사용하며, 인식 결과는 클립보드로 자동 복사됩니다.

> 이 프로젝트는 전부 바이브 코딩으로 만들었습니다. 코드는 [Claude Code](https://claude.com/claude-code)(Claude Opus 5.5)로 작성했습니다.

- 외부 서버 없이 로컬(`127.0.0.1`)에서만 동작
- 모델을 미리 로드하고 예열해 두므로 요청이 오면 바로 처리 (일반 캡처 기준 약 0.1~0.2초)
- 트레이 메뉴에서 OCR 언어 선택 (한국어, 영어, 일본어, 중국어 등 59개)
- 트레이 아이콘으로 상태 표시, 마지막 결과 다시 복사 가능

## 설치

Python 3.14 기준입니다.

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 실행

```bat
.venv\Scripts\pythonw.exe -m rapidocr_sharex_server
```

`RapidOCRShareXServer.pyw`를 더블클릭해도 됩니다.

언어별 모델은 처음 사용할 때 내려받습니다. 이미 실행 중이면 새로 띄운 프로세스는 바로 종료됩니다.

### 빌드 (선택)

PyInstaller로 실행 파일을 만들 수 있습니다.

```bat
build.bat
```

결과물은 `dist\RapidOCRShareXServer\RapidOCRShareXServer.exe`입니다. Windows 시작 시 자동 실행하려면 이 파일의 바로가기를 `shell:startup` 폴더에 넣으면 됩니다.

## ShareX 설정

1. **대상 → 사용자 지정 업로더 설정**에서 새 업로더를 추가합니다.
   - 대상 유형: `이미지 업로더`
   - 요청 메서드: `POST`
   - 요청 URL: `http://127.0.0.1:18765/ocr`
   - 본문(Body): `Binary`
   - URL: `{response}`
2. **대상 → 이미지 업로더**에서 방금 만든 업로더를 선택합니다.
3. 캡처 후 작업에 **이미지를 호스트에 업로드**를 켭니다. OCR 전용 단축키를 따로 만들려면 작업 설정을 재정의한 단축키를 하나 추가하면 됩니다.

서버가 결과를 클립보드에 직접 복사하므로, ShareX 쪽에서 URL 복사를 꺼 두어도 됩니다.

## API

| 항목 | 값 |
| --- | --- |
| 엔드포인트 | `POST http://127.0.0.1:18765/ocr` |
| 요청 본문 | 이미지 바이너리 (PNG, JPG 등, 최대 32MB) |
| 응답 | `text/plain; charset=utf-8`, 인식된 줄을 `\n`으로 연결 |

```bat
curl --data-binary @capture.png http://127.0.0.1:18765/ocr
```

## 트레이 아이콘

| 오른쪽 아래 점 | 상태 |
| --- | --- |
| 회색 | 모델 로딩 중 |
| 초록 | 대기 중 |
| 주황 | 처리 중 |
| 빨강 | 오류 (`ocr_server.log` 확인) |

아이콘을 클릭하면 마지막 결과를 다시 복사합니다.

### OCR 언어

트레이 메뉴의 **Language**에서 인식할 언어를 고릅니다. 기본값은 한국어입니다.

- 고르면 백그라운드에서 모델을 새로 불러오며, 그동안 들어온 요청은 이전 언어로 처리합니다.
- 선택한 언어는 `RapidOCRShareXServer.json`에 저장되어 다시 실행해도 유지됩니다.
- 언어 목록은 RapidOCR이 제공하는 모델에서 읽어옵니다. PP-OCRv6이 지원하는 언어는 v6을, 나머지는 PP-OCRv5를 사용합니다.

## 참고

- **성능**: AMD CPU(Ryzen 9 9955HX3D)에서도 OpenVINO가 onnxruntime보다 약 2.5배 빨라 OpenVINO를 기본으로 사용합니다.
- **파일 위치**: 설정(`RapidOCRShareXServer.json`)과 로그(`ocr_server.log`)는 exe가 있는 폴더(소스 실행 시 저장소 루트)에 생깁니다. 로그에는 요청별 처리 시간과 오류가 기록됩니다.
