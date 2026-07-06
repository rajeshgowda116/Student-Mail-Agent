import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import os
from pathlib import Path

import uvicorn
import webview


HOST = "127.0.0.1"
PORT = 8000
APP_URL = f"http://{HOST}:{PORT}/"
DOCS_URL = f"http://{HOST}:{PORT}/docs"
PANEL_WIDTH = 420
FULL_APP_WIDTH = 1100
FULL_APP_HEIGHT = 750
SCREEN_MARGIN = 24


class DesktopAPI:
    def __init__(self) -> None:
        self._window: webview.Window | None = None

    def set_window(self, window: webview.Window) -> None:
        self._window = window

    def hide_window(self) -> dict[str, str]:
        if self._window is None:
            return {"status": "error", "message": "Desktop window is not ready."}

        try:
            self._window.hide()
            print("Side panel hidden.")
            return {"status": "ok"}
        except Exception as exc:
            print(f"Could not hide side panel: {exc}")
            return {"status": "error", "message": str(exc)}

    def open_full_app(self) -> dict[str, str]:
        if self._window is None:
            return {"status": "error", "message": "Desktop window is not ready."}

        try:
            width, height, x_position, y_position = get_full_app_geometry()
            self._window.resize(width, height)
            self._window.move(x_position, y_position)
            print("Expanded desktop window to full app mode.")
            return {"status": "ok"}
        except Exception as exc:
            print(f"Could not resize desktop window: {exc}")
            return {"status": "error", "message": str(exc)}

    def open_in_browser(self, url: str) -> dict[str, str]:
        import webbrowser
        try:
            webbrowser.open(url)
            print(f"Opened URL in system browser: {url}")
            return {"status": "ok"}
        except Exception as exc:
            print(f"Could not open URL {url}: {exc}")
            return {"status": "error", "message": str(exc)}


def is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((host, port)) == 0


def is_fastapi_ready() -> bool:
    try:
        with urllib.request.urlopen(APP_URL, timeout=1.5) as response:
            content_type = response.headers.get("content-type", "")
            return response.status == 200 and "text/html" in content_type
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def wait_for_fastapi(timeout_seconds: int = 15) -> bool:
    print("Waiting for FastAPI server...")
    deadline = time.time() + timeout_seconds

    while time.time() < deadline:
        if is_fastapi_ready():
            print("FastAPI server is ready.")
            return True
        time.sleep(0.4)

    return False


def run_fastapi_server() -> None:
    config = uvicorn.Config(
        "app.main:app",
        host=HOST,
        port=PORT,
        log_level="warning",
        reload=False,
    )
    server = uvicorn.Server(config)
    server.run()


def start_fastapi_background() -> None:
    if is_fastapi_ready():
        print("FastAPI server is already running.")
        return

    if is_port_open(HOST, PORT):
        print(f"Port {PORT} is already in use, but the To-Do API did not respond correctly.")
        print("Please close the other program using this port, or stop the existing server.")
        sys.exit(1)

    print("Starting FastAPI server...")
    server_thread = threading.Thread(target=run_fastapi_server, daemon=True)
    server_thread.start()

    if not wait_for_fastapi():
        print("FastAPI readiness check timed out. Desktop app cannot start.")
        sys.exit(1)


def get_primary_screen_size() -> tuple[int, int]:
    try:
        import ctypes

        user32 = ctypes.windll.user32
        return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
    except Exception:
        return 1366, 768


def get_window_geometry() -> tuple[int, int, int, int]:
    screen_width, screen_height = get_primary_screen_size()
    panel_height = max(620, int(screen_height * 0.9))
    panel_height = min(panel_height, screen_height - (SCREEN_MARGIN * 2))
    x_position = max(0, screen_width - PANEL_WIDTH - SCREEN_MARGIN)
    y_position = max(SCREEN_MARGIN, int((screen_height - panel_height) / 2))
    return PANEL_WIDTH, panel_height, x_position, y_position


def get_full_app_geometry() -> tuple[int, int, int, int]:
    screen_width, screen_height = get_primary_screen_size()
    width = min(FULL_APP_WIDTH, screen_width - (SCREEN_MARGIN * 2))
    height = min(FULL_APP_HEIGHT, screen_height - (SCREEN_MARGIN * 2))
    x_position = max(SCREEN_MARGIN, int((screen_width - width) / 2))
    y_position = max(SCREEN_MARGIN, int((screen_height - height) / 2))
    return width, height, x_position, y_position


def create_desktop_window(api: DesktopAPI) -> webview.Window:
    width, height, x_position, y_position = get_window_geometry()
    window_options = {
        "title": "AI Gmail To-Do Agent",
        "url": APP_URL,
        "width": width,
        "height": height,
        "x": x_position,
        "y": y_position,
        "resizable": True,
        "js_api": api,
    }

    try:
        return webview.create_window(on_top=True, **window_options)
    except TypeError:
        return webview.create_window(**window_options)


def main() -> None:
    project_root = Path(__file__).resolve().parent
    os.chdir(project_root)
    sys.path.insert(0, str(project_root))

    start_fastapi_background()

    print("Starting desktop side panel...")
    api = DesktopAPI()

    try:
        window = create_desktop_window(api)
        api.set_window(window)

        webview.start(
            gui="edgechromium",
            debug=False
        )

    except Exception as exc:
        print(f"pywebview failed to create the desktop window: {exc}")
        print(f"You can still open the web app manually at {APP_URL}")
        print(f"Swagger documentation is available at {DOCS_URL}")
        sys.exit(1)



if __name__ == "__main__":
    main()
