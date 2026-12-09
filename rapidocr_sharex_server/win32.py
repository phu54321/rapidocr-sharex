"""
Windows 전용 프로세스 설정.
"""

import ctypes
import logging
from ctypes import wintypes

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

kernel32.CreateMutexW.argtypes = (
    wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR
)
kernel32.CreateMutexW.restype = wintypes.HANDLE

kernel32.GetCurrentProcess.restype = wintypes.HANDLE

kernel32.SetProcessInformation.argtypes = (
    wintypes.HANDLE, ctypes.c_int,
    ctypes.c_void_p, wintypes.DWORD
)
kernel32.SetProcessInformation.restype = wintypes.BOOL


# ── Singleton ──────────────────────────────

MUTEX_NAME = "Local\\RapidOCRShareXServer_Singleton"
ERROR_ALREADY_EXISTS = 183
_mutex = None


def acquire_singleton():
    """이미 실행 중이면 False 반환. 핸들은 프로세스 종료 시 자동 해제."""
    global _mutex
    _mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


# ── Power throttling ───────────────────────

class PROCESS_POWER_THROTTLING_STATE(ctypes.Structure):
    _fields_ = [
        ("Version", wintypes.ULONG),
        ("ControlMask", wintypes.ULONG),
        ("StateMask", wintypes.ULONG),
    ]


ProcessPowerThrottling = 4
THROTTLING_EXECUTION_SPEED = 0x1


def disable_power_throttling():
    """
    Windows 11은 창 없는 트레이 프로세스에 EcoQoS를 걸어
    CPU를 ~1코어 수준으로 제한한다 (OCR 0.14s → 1.4s+).
    프로세스 단위로 명시적으로 해제한다.
    """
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
