# PyInstaller recipe: one self-contained, windowed ZKPresence.exe.
# Build with build.bat (Windows) or: pyinstaller packaging/zkreport.spec --clean --noconfirm
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent

# pyinstaller-hooks-contrib ships hooks for psycopg_binary, keyring and tzdata; they only
# need the modules to be named because psycopg and keyring load them dynamically.
hiddenimports = [
    *collect_submodules("zkreport"),
    "psycopg_binary", "psycopg_binary.pq", "psycopg_binary._psycopg", "psycopg_binary._uuid",
    "tzdata",
    "PyQt6.QtPrintSupport",
]
if sys.platform == "win32":
    hiddenimports += ["keyring.backends.Windows", "win32ctypes.core"]

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[],
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "PyQt6.QtWebEngineCore", "PyQt6.QtQml", "PyQt6.QtQuick",
              "PyQt6.QtMultimedia", "PyQt6.QtBluetooth", "PyQt6.Qt3DCore"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ZKPresence",
    console=False,          # windowed app, no black console
    upx=False,              # UPX-packed files trigger more antivirus warnings
    runtime_tmpdir=None,
)
