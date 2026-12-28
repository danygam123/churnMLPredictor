"""Run the authenticated local FastAPI app with a stdin graceful-stop hook."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import uvicorn

APP_DIR = Path(__file__).resolve().parents[2]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from backend.main import app


def main() -> None:
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=8000,
            log_level="warning",
            access_log=False,
        )
    )

    def read_control() -> None:
        for line in sys.stdin:
            if line.strip() == "CRAM_E2E_STOP":
                server.should_exit = True
                return

    threading.Thread(target=read_control, daemon=True).start()
    server.run()
    print("FastAPI test server stopped", flush=True)


if __name__ == "__main__":
    main()
