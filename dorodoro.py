"""Application entry point with a startup error dialog for invalid pets."""

import tkinter as tk
from tkinter import messagebox

from app import DorodoroApp, TRANSPARENT
from settings import settings_path
import logging
from logging.handlers import RotatingFileHandler
import ctypes, hashlib, getpass
import traceback
from pathlib import Path


def log_failure(logger, label, exc_type, tb):
    # Keep only exception class and source basenames/line numbers.
    # No raw exception text or absolute traceback paths enter the log.
    frames = traceback.extract_tb(tb)
    location = " > ".join(f"{Path(frame.filename).name}:{frame.lineno}" for frame in frames[-8:])
    logger.error("%s: %s (%s)", label, exc_type.__name__, location)


def main():
    logger = logging.getLogger("DaFeiYuTimer")
    logger.setLevel(logging.INFO)
    try:
        log_path = settings_path().with_name("runtime.log")
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(log_path, maxBytes=65536, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    except OSError:
        logger.addHandler(logging.NullHandler())
    root = None
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    # Local namespace restricts the mutex to the Windows session.
    name = "Local\\DaFeiYuTimer-" + hashlib.sha256(getpass.getuser().encode()).hexdigest()[:20]
    mutex = kernel.CreateMutexW(None, False, name)
    error = ctypes.get_last_error()
    if not mutex:
        logger.error("mutex unavailable: %s", error)
        return
    try:
        if error == 183:
            logger.info("duplicate launch ignored")
            return
        logger.info("startup")
        ctypes.windll.user32.SetProcessDPIAware()
        root = tk.Tk()
        root.withdraw()
        root.report_callback_exception = lambda exc, value, tb: log_failure(
            logger, "Tk callback failed", exc, tb)
        app = DorodoroApp(root)
        root.deiconify()
        def mapped():
            root.wm_attributes("-transparentcolor", TRANSPARENT)
            app._apply_shape()
            logger.info("mapped Tk %s, transparent color %s", root.tk.call("info", "patchlevel"),
                        root.wm_attributes("-transparentcolor"))
        root.after_idle(mapped)
        root.mainloop()
        logger.info("closed")
    except Exception as exc:
        log_failure(logger, "startup or runtime failure", type(exc), exc.__traceback__)
        if root is not None:
            try: messagebox.showerror("大肥鱼番茄钟", "启动失败，请查看 runtime.log。")
            finally: root.destroy()
    finally:
        kernel.CloseHandle(mutex)


if __name__ == "__main__":
    main()
