# RapidOCR ShareX Server

[한국어](README.md) | **English**

A tray-resident server that runs OCR locally on images captured with ShareX.
It uses [RapidOCR](https://github.com/RapidAI/RapidOCR) with OpenVINO, and copies the recognized text to the clipboard automatically.

> This project is fully vibe-coded: the code was written with [Claude Code](https://claude.com/claude-code) (Claude Opus 5.5).

- Runs entirely on your machine (`127.0.0.1`), no external server
- Models are preloaded and warmed up, so requests are handled immediately (about 0.1–0.2s for a typical capture)
- Choose the OCR language from the tray menu (59 languages, including English, Korean, Japanese and Chinese)
- Tray icon shows the current status; copy the last result again from the menu

## Installation

Requires Python 3.14.

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Running

```bat
.venv\Scripts\pythonw.exe -m rapidocr_sharex_server
```

You can also double-click `RapidOCRShareXServer.pyw`.

Each language's model is downloaded the first time it is used. If the server is already running, a newly started instance exits immediately.

### Building (optional)

You can build an executable with PyInstaller.

```bat
build.bat
```

The output is `dist\RapidOCRShareXServer\RapidOCRShareXServer.exe`. To start it with Windows, put a shortcut to it in the `shell:startup` folder.

## ShareX setup

1. In **Destinations → Custom uploader settings**, add a new uploader:
   - Destination type: `Image uploader`
   - Method: `POST`
   - Request URL: `http://127.0.0.1:18765/ocr`
   - Body: `Binary`
   - URL: `{response}`
2. In **Destinations → Image uploader**, select the uploader you just created.
3. Enable **Upload image to host** in your after-capture tasks. For a dedicated OCR hotkey, add a hotkey with overridden task settings.

The server copies the result to the clipboard itself, so you can turn off URL copying in ShareX.

## API

| Item | Value |
| --- | --- |
| Endpoint | `POST http://127.0.0.1:18765/ocr` |
| Request body | Raw image bytes (PNG, JPG, etc., up to 32MB) |
| Response | `text/plain; charset=utf-8`, recognized lines joined with `\n` |

```bat
curl --data-binary @capture.png http://127.0.0.1:18765/ocr
```

## Tray icon

| Dot in the bottom-right | Status |
| --- | --- |
| Gray | Loading model |
| Green | Ready |
| Orange | Processing |
| Red | Error (see `ocr_server.log`) |

Clicking the icon copies the last result again.

### OCR language

Pick the recognition language under **Language** in the tray menu. The default is Korean.

- The new model loads in the background; requests that arrive meanwhile are handled with the previous language.
- The selection is saved to `RapidOCRShareXServer.json` and kept across restarts.
- The language list is read from the models RapidOCR provides. Languages supported by PP-OCRv6 use v6; the rest use PP-OCRv5.

## Notes

- **Performance**: OpenVINO is used by default because it is about 2.5× faster than onnxruntime, even on an AMD CPU (Ryzen 9 9955HX3D).
- **File locations**: The config (`RapidOCRShareXServer.json`) and log (`ocr_server.log`) are created next to the exe (or in the repository root when running from source). The log records per-request timings and errors.
