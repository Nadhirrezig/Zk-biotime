# ZK Rapport de présence

Read-only attendance reporting over a ZKBio Time 9 PostgreSQL database (PyQt6, French UI).
Project context and rules: `CLAUDE.md`.

## Windows setup

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

## Run

```bat
python -m zkreport
```

Settings are stored in `%APPDATA%\ZKReport\ZKReport\settings.db` (override with the
`ZKREPORT_SETTINGS` environment variable). The DB password, if any, is stored in the
Windows Credential Manager. Every DB session is read-only.

## Tests

```bat
pytest
```

## Build the Windows .exe

On a Windows PC with Python 3.12 installed ("Add python.exe to PATH" checked), from the
project folder:

```bat
build.bat
```

It creates `.venv-build`, installs the dependencies, runs the tests, then builds
`dist\ZKPresence.exe` (one self-contained file, no console window). Use
`build.bat --sans-tests` to skip the tests. Copy `ZKPresence.exe` to the client PC and
double-click it; settings are created in `%APPDATA%\ZKReport\ZKReport\settings.db`.
If the app cannot start, the error is shown and saved in `%APPDATA%\ZKReport\crash.log`.

Build recipe: `packaging/zkreport.spec` (PyInstaller), entry point `packaging/launcher.py`.
