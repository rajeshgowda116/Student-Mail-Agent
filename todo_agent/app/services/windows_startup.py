import sys
from pathlib import Path


APP_RUN_KEY = "AI Gmail To-Do Agent"
RUN_REGISTRY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


class WindowsStartupError(Exception):
    """Raised when Windows startup registration cannot be changed."""


def set_startup_enabled(enabled: bool) -> None:
    if not sys.platform.startswith("win"):
        return

    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_REGISTRY_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_RUN_KEY, 0, winreg.REG_SZ, _startup_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_RUN_KEY)
                except FileNotFoundError:
                    pass
    except OSError as exc:
        raise WindowsStartupError("Windows startup setting could not be updated.") from exc


def _startup_command() -> str:
    project_root = Path(__file__).resolve().parents[2]
    desktop_script = project_root / "desktop.py"

    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'

    pythonw = Path(sys.executable).with_name("pythonw.exe")
    executable = pythonw if pythonw.exists() else Path(sys.executable)
    return f'"{executable}" "{desktop_script}"'
