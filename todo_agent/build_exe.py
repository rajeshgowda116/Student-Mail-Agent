import subprocess
import sys
from pathlib import Path


def main() -> None:
    print("Preparing to build standalone executable...")

    # Ensure we are in the correct directory
    project_root = Path(__file__).resolve().parent
    import os
    os.chdir(project_root)

    # Check and install PyInstaller if needed
    try:
        import PyInstaller
    except ImportError:
        print("PyInstaller is not installed. Installing it now...")
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
            print("PyInstaller installed successfully.")
        except subprocess.CalledProcessError as exc:
            print(f"Error installing PyInstaller: {exc}")
            sys.exit(1)

    print("Building executable with PyInstaller...")
    # Note: On Windows, use semi-colon ';' as data paths separator
    cmd = [
        "pyinstaller",
        "--clean",
        "-y",
        "--onedir",
        "--noconsole",
        "--name",
        "AIGmailTodoAgent",
        "--add-data",
        "app/static;app/static",
        "--add-data",
        "app/templates;app/templates",
        "desktop.py",
    ]

    try:
        subprocess.run(cmd, check=True)
        print("\n" + "=" * 70)
        print("BUILD SUCCESSFUL!")
        print("Your standalone executable is in: todo_agent/dist/AIGmailTodoAgent/AIGmailTodoAgent.exe")
        print("=" * 70)
    except subprocess.CalledProcessError as exc:
        print(f"Packaging failed: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
