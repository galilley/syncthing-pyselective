#!/usr/bin/env bash
#
# Remove the desktop entry and the application icon installed by
# install-desktop.sh, then refresh the desktop database.
#
# The script is idempotent: it succeeds whether or not the entry is
# currently installed.
#
# Usage:
#   ./scripts/uninstall-desktop.sh

set -euo pipefail
cd "$(dirname "$0")"

DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
DEST_APPS="${DATA_HOME}/applications"
DEST_ICONS="${DATA_HOME}/icons/hicolor/512x512/apps"
HICOLOR="${DATA_HOME}/icons/hicolor"
DESKTOP="${DEST_APPS}/syncthing-pysel.desktop"
ICON="${DEST_ICONS}/syncthing-pysel.png"

removed=0

if [ -f "${DESKTOP}" ]; then
    rm -f "${DESKTOP}"
    removed=1
    echo "Removed: ${DESKTOP}"
fi

if [ -f "${ICON}" ]; then
    rm -f "${ICON}"
    removed=1
    echo "Removed: ${ICON}"
fi

# index.theme is removed only if it still carries the exact content that
# install-desktop.sh wrote; a pre-existing or hand-edited one is kept.
INDEX_THEME="${HICOLOR}/index.theme"
if [ -f "${INDEX_THEME}" ] \
    && [ "$(cat "${INDEX_THEME}")" = "$(printf '[Icon Theme Directory]\nName=PySelective\nComment=Application icons for Syncthing PySelective')" ]; then
    rm -f "${INDEX_THEME}"
    removed=1
    echo "Removed: ${INDEX_THEME}"
fi

# refresh the shell caches first, so the shell registers the removals
# (best effort, the tools may be absent)
command -v update-desktop-database >/dev/null 2>&1 \
    && update-desktop-database "${DEST_APPS}" || true
command -v gtk-update-icon-cache >/dev/null 2>&1 \
    && gtk-update-icon-cache -f "${HICOLOR}" 2>/dev/null || true

# drop the caches the refresh tools generated during the install, so the
# directories below can be removed too (safe: they are rebuilt on demand)
rm -f "${HICOLOR}/icon-theme.cache" "${DEST_APPS}/mimeinfo.cache"

# drop the directories created by the install if they are empty now
for dir in "${DEST_ICONS}" "${DEST_ICONS%/apps}" "${HICOLOR}" "${DATA_HOME}/icons"; do
    rmdir "${dir}" 2>/dev/null || true
done

if [ "${removed}" -eq 0 ]; then
    echo "Nothing to remove: the desktop entry is not installed."
else
    echo
    echo "Done. If the taskbar still shows the old icon, log out and in once"
    echo "(the shell caches the window-to-desktop-entry mapping)."
fi
