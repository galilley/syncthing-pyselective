#!/usr/bin/env bash
#
# Install the desktop entry and the application icon so that the desktop
# environment (KDE Plasma on Wayland in particular) shows the app's icon
# in the taskbar instead of a generic one.
#
# The application identifies itself to the desktop shell by the desktop
# entry name (QGuiApplication::setDesktopFileName in main.py), so the entry
# must be named syncthing-pysel.desktop and its Exec must point to the
# executable that is actually started.
#
# Usage:
#   ./scripts/install-desktop.sh [path-to-executable]
#
# The default is dist/syncthing-pysel (the output of ./build.sh).

set -euo pipefail
cd "$(dirname "$0")"

BIN="${1:-dist/syncthing-pysel}"
if [ ! -x "${BIN}" ]; then
    echo "error: executable not found or not executable: ${BIN}" >&2
    exit 1
fi
BIN="$(readlink -f "${BIN}")"

DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
DEST_APPS="${DATA_HOME}/applications"
DEST_ICONS="${DATA_HOME}/icons/hicolor/512x512/apps"
mkdir -p "${DEST_APPS}" "${DEST_ICONS}"

# install the icon (512x512, the shell scales it for smaller sizes)
cp ../icons/syncthing_pysel.png "${DEST_ICONS}/syncthing-pysel.png"

# install the desktop entry, pointing Exec to the given executable
sed "s|^Exec=.*|Exec=${BIN}|" ../syncthing-pysel.desktop > "${DEST_APPS}/syncthing-pysel.desktop"

# a minimal hicolor index so the icon cache can be built (KDE Plasma
# reads the icons directly, GTK-based shells use the cache)
HICOLOR="${DATA_HOME}/icons/hicolor"
[ -f "${HICOLOR}/index.theme" ] || printf '[Icon Theme Directory]\nName=PySelective\nComment=Application icons for Syncthing PySelective\n' > "${HICOLOR}/index.theme"

# refresh the shell caches if the tools are available (best effort)
command -v update-desktop-database >/dev/null 2>&1 \
    && update-desktop-database "${DEST_APPS}" || true
command -v gtk-update-icon-cache >/dev/null 2>&1 \
    && gtk-update-icon-cache -f "${HICOLOR}" || true

echo "Installed: ${DEST_APPS}/syncthing-pysel.desktop"
echo "Installed: ${DEST_ICONS}/syncthing-pysel.png"
echo "Exec:      ${BIN}"
echo
echo "Start the application from the menu or run it directly; the taskbar"
echo "should now show the Syncthing PySelective icon. If the taskbar still"
echo "shows the generic icon, log out and in once (the shell caches the"
echo "window-to-desktop-entry mapping)."
