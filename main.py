#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import argparse
import datetime

__version__ = "0.3.1"

try:
    from PySide2 import QtWidgets
except:
    from PyQt5 import QtWidgets

from MainWindow import MainWindow

def createParser():
    parser = argparse.ArgumentParser()
    parser.add_argument('-v', '--verbose', action = 'store_true', help = 'print more info about actions')
    parser.add_argument('-vv', '--debug', action = 'store_true', help = 'output all messages for debug purposes')
    parser.add_argument('-l', '--logfile', nargs='?', default = '', help = 'set log file name (default: pysel-<timestamp>.log, e.g. pysel-2026-12-27_12-30-45.log)')
    parser.add_argument('--show-invalid', action = 'store_true', help = 'highlight invalid items')
    parser.add_argument('--version', action='version', version=f"PySel {__version__}")
    return parser

if __name__ == "__main__":
    import sys
    parser = createParser()
    namespace = parser.parse_args()
    loglev = logging.WARNING
    if namespace.debug:
        loglev = logging.DEBUG
    elif namespace.verbose:
        loglev = logging.INFO
    
    if namespace.logfile is None:
        # Default log file name with a human-readable ISO timestamp
        # (colons replaced with dashes, as they are not filesystem-friendly)
        logfile = "pysel-" + datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S') + ".log"
        logging.basicConfig(format='%(asctime)s [%(levelname)s] %(name)s - %(message)s', level=loglev, filename = logfile)
    elif namespace.logfile != '':
        logfile = namespace.logfile
        logging.basicConfig(format='%(asctime)s [%(levelname)s] %(name)s - %(message)s', level=loglev, filename = logfile)
    else:
        logging.basicConfig(format='%(asctime)s [%(levelname)s] %(name)s - %(message)s', level=loglev)

    logger = logging.getLogger("PySel")
    logger.info('PySelective started (version %s)', __version__)
    app = QtWidgets.QApplication(sys.argv)
    # identify the application to the desktop environment; desktop shells
    # (KDE Plasma on Wayland in particular) use the desktop entry name to
    # find the .desktop file and show its icon in the taskbar, otherwise
    # a generic application icon is displayed
    app.setApplicationName("syncthing-pysel")
    # setDesktopFileName is available since Qt 5.13
    if hasattr(app, "setDesktopFileName"):
        app.setDesktopFileName("syncthing-pysel")
    mw = MainWindow(namespace)
    mw.show()
    sys.exit(app.exec_())

