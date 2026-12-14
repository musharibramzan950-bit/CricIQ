"""Portable localhost launcher. Run from any working directory."""

import logging
import os
import sys
import threading
import time
import urllib.request
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
os.environ.update(OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2")
sys.dont_write_bytecode = True
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    handlers=[
        RotatingFileHandler(
            "criciq.log", maxBytes=2000000, backupCount=2, encoding="utf8"
        )
    ],
)
port = int(os.getenv("CRICIQ_PORT", 8124))
url = f"http://127.0.0.1:{port}"


def ready():
    try:
        with urllib.request.urlopen(url + "/api/catalog", timeout=2) as f:
            return b"competitions" in f.read()
    except OSError:
        return False


def launch():
    for i in range(180):
        if ready():
            webbrowser.open(url)
            break
        time.sleep(1)


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    check = "--check" in sys.argv
    browser = (
        not check
        and "--no-browser" not in sys.argv
        and not os.getenv("CRICIQ_NO_BROWSER")
    )
    if not check and ready():
        print("CricIQ is already running at", url)
        if browser:
            webbrowser.open(url)
        sys.exit()
    print("Starting CricIQ. Loading local data and models...", flush=True)
    import uvicorn

    from backend.api import app, engine

    if check:
        assert Path("dist/index.html").is_file()
        print(engine.n, "historical matches. Model version", engine.version)
        sys.exit()
    if browser:
        threading.Thread(target=launch, daemon=True).start()
    print("CricIQ is available at", url, "  Press Ctrl+C to stop.", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)
