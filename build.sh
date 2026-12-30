#!/usr/bin/env bash
#
# Build a standalone Linux executable for Syncthing PySelective with PyInstaller.
#
# Usage:
#   ./build.sh          build a single-file executable (default)
#   ./build.sh onedir   build an executable + data directory instead
#
# The result is placed in dist/syncthing-pysel (single file) or dist/syncthing-pysel/
# (directory). It bundles the Python interpreter, the Qt binding in use
# (PySide2 or PyQt5) and the icons/, so it can be copied to another machine
# of the same OS and architecture and run without any installed Python.
#
# NOTE: PyInstaller does not cross-compile: run this script on the OS the
# executable is for (build.sh works on both Linux and Windows; the --add-data
# separator is ': ' on Linux/macOS and ';' on Windows, which is handled below).

set -euo pipefail
cd "$(dirname "$0")"

case "$(uname -s)" in
    Windows*|MINGW*|MSYS*|CYGWIN*) DATA_SEP=';' ;;
    *) DATA_SEP=':' ;;
esac

APP_NAME="syncthing-pysel"
ENTRY="main.py"
ICON_PNG="icons/syncthing_pysel.png"
ICON_ICO="icons/syncthing_pysel.ico"

MODE="${1:-onefile}"

if python3 -c "import PySide2" 2>/dev/null; then
    QT_BIND="PySide2"
elif python3 -c "import PyQt5" 2>/dev/null; then
    QT_BIND="PyQt5"
else
    echo "error: neither PySide2 nor PyQt5 is available for python3" >&2
    exit 1
fi
echo "Using Qt binding: ${QT_BIND}"

PYINSTALLER_ARGS=(
    --name "${APP_NAME}"
    --clean
    --noconfirm
    --add-data "${ICON_PNG}${DATA_SEP}icons"
)

# embed the application icon into the executable
[ -f "${ICON_ICO}" ] && PYINSTALLER_ARGS+=(--icon "${ICON_ICO}")

case "${MODE}" in
    onefile)
        PYINSTALLER_ARGS+=(--onefile)
        ;;
    onedir)
        PYINSTALLER_ARGS+=(--onedir)
        ;;
    *)
        echo "unknown mode: ${MODE} (expected 'onefile' or 'onedir')" >&2
        exit 1
        ;;
esac

python3 -m PyInstaller "${PYINSTALLER_ARGS[@]}" "${ENTRY}"

echo
echo "Build complete: dist/${APP_NAME}"
case "${MODE}" in
    onefile)
        case "$(uname -s)" in
            Windows*|MINGW*|MSYS*|CYGWIN*) echo "Run it with:    dist\\${APP_NAME}.exe" ;;
            *) echo "Run it with:    ./dist/${APP_NAME}" ;;
        esac
        ;;
    onedir)
        case "$(uname -s)" in
            Windows*|MINGW*|MSYS*|CYGWIN*) echo "Run it with:    dist\\${APP_NAME}\\${APP_NAME}.exe" ;;
            *) echo "Run it with:    ./dist/${APP_NAME}/${APP_NAME}" ;;
        esac
        ;;
esac
