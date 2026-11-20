"""PyInstaller entry point for ZKPresence.exe.

The .exe has no console window, so an error at startup would close it silently.
This launcher writes the traceback to %APPDATA%\\ZKReport\\crash.log and shows it.
"""
import os
import sys
import traceback
from pathlib import Path


def _log_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / "ZKReport"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _report(exc_type, exc, tb) -> None:
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    log = _log_dir() / "crash.log"
    try:
        log.write_text(text, encoding="utf-8")
    except OSError:
        pass
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "ZK Présence",
                             f"Une erreur inattendue est survenue.\n\n{exc}\n\n"
                             f"Détails enregistrés dans :\n{log}")
    except Exception:
        pass


def run() -> int:
    sys.excepthook = _report
    try:
        from zkreport.__main__ import main
        return main()
    except Exception:
        _report(*sys.exc_info())
        return 1


if __name__ == "__main__":
    sys.exit(run())
