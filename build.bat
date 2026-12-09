@echo off
pyinstaller .\RapidOCRShareXServer.pyw --collect-all rapidocr --collect-all openvino --collect-all bidi --icon rapidocr.ico
