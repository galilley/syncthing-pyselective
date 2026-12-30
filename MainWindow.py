# -*- coding: utf-8 -*-

import os
import sys
import json
import shutil

def resource_path(*relative):
    # resolve a path to a bundled resource (e.g. an icon) both when running
    # from source and from a PyInstaller-frozen executable
    base = getattr(sys, '_MEIPASS', None)
    if base is None:
        # not frozen, fall back to the directory of this file
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *relative)

try:
    from PySide2 import QtCore
    from PySide2 import QtGui
    from PySide2 import QtWidgets
except:
    from PyQt5.QtCore import pyqtSlot as Slot
    from PyQt5 import QtCore
    from PyQt5 import QtGui
    from PyQt5 import QtWidgets

from SyncthingAPI import SyncthingAPI, escapeIgnorePath
from FileSystem import FileSystem
from TreeModel import TreeModel
import ItemProperty as iprop

import logging
logger = logging.getLogger("PySel.MainWindow")

# use helloword from https://evileg.com/ru/post/63/
class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, ns):
        super(MainWindow, self).__init__()
        self._qtver = \
                (int(QtCore.qVersion().split('.')[0]) << 16) + \
                (int(QtCore.qVersion().split('.')[1]) << 8) + \
                int(QtCore.qVersion().split('.')[2])
        logger.debug("Runtime Qt version {0} ({1})".format(QtCore.qVersion(), self._qtver))
        self.setMinimumSize(QtCore.QSize(150, 250))
        self.setWindowTitle("Syncthing PySelective")
        self.setWindowIcon(QtGui.QIcon(resource_path('icons', 'syncthing_pysel.png')))
        central_widget = QtWidgets.QWidget(self)
        self.cw = central_widget
        self.setCentralWidget(central_widget)

        grid_layout = QtWidgets.QGridLayout(central_widget)

        widget = QtWidgets.QLabel("Choise the folder:", self)
        widget.setAlignment(QtCore.Qt.AlignCenter)
        grid_layout.addWidget(widget, 0, 0, 1, 2)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)

        widget = QtWidgets.QComboBox(central_widget)
        widget.currentIndexChanged[int].connect(self.folderSelected)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)
        self.cbfolder = widget

        widget = QtWidgets.QLabel(\
            "Legend: <b>syncing, <font color='darkGray'>ignored</font>, " + \
            "<font color='darkGreen'>newlocal</font>, " + \
            "<font color='red'>conflict</font>, " + \
            "<font color='blue'>exists</font>, " + \
            "<font color='#aaaa00'>globalignore</font></b>", self)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)

        widget = QtWidgets.QTreeView(central_widget)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)
        self.tv = widget
        self.tm = TreeModel(parent=self.tv)
        self.tm.showinvalid = ns.show_invalid
        self.tv.setModel(self.tm)
        self.tv.header().setSectionsMovable(True)
        if self._qtver >= 0x050B00: # >= 5.11
            self.tv.header().setFirstSectionMovable(True)
        self.tv.expanded.connect(self.updateSectionInfo)

        # create context menu
        self.cm = QtWidgets.QMenu(self)
        infoAct = self.cm.addAction("Info")
        infoAct.triggered.connect(self.actInfo)
        self.rmAct = self.cm.addAction("Remove")
        self.rmAct.setEnabled(False)
        self.rmAct.triggered.connect(self.actRemove)

        widget = QtWidgets.QPushButton("Get file tree", central_widget)
        widget.clicked.connect(self.btGetClicked)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)

        widget = QtWidgets.QPushButton("Submit changes", central_widget)
        widget.clicked.connect(self.btSubmitClicked)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)

        widget = QtWidgets.QLabel("URL:", self)
        grid_layout.addWidget( widget, row+1, column, 1, 1)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)
        self.leURL = QtWidgets.QLineEdit(central_widget)
        self.leURL.editingFinished.connect(self.leSaveURL)
        if self._qtver >= 0x050C00: # >= 5.12
            self.leURL.inputRejected.connect(self.leRestoreURL)
        grid_layout.addWidget( self.leURL, row, column+1, cols, rows)

        widget = QtWidgets.QLabel("API Key:", self)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)
        self.leKey = QtWidgets.QLineEdit(central_widget)
        # obfuscate the API key by default, it can be revealed by the toggle button
        self.leKey.setEchoMode(QtWidgets.QLineEdit.Password)
        self.leKey.editingFinished.connect(self.leSaveKeyAPI)
        if self._qtver >= 0x050C00: # >= 5.12
            self.leKey.inputRejected.connect(self.leRestoreKeyAPI)
        self.btShowKey = QtWidgets.QPushButton("Show", central_widget)
        self.btShowKey.setCheckable(True)
        self.btShowKey.toggled.connect(self.btShowKeyToggled)
        key_layout = QtWidgets.QHBoxLayout()
        key_layout.addWidget( self.leKey)
        key_layout.addWidget( self.btShowKey)
        grid_layout.addLayout( key_layout, row, column+1, cols, rows)

        widget = QtWidgets.QLabel("Syncthing version:", self)
        grid_layout.addWidget( widget, row+1, column, cols, rows)
        index = grid_layout.indexOf(widget)
        row, column, cols, rows = grid_layout.getItemPosition(index)
        logger.debug(index)
        self.lver = QtWidgets.QLabel("None", self)
        grid_layout.addWidget(self.lver, row, column+1, cols, rows)

        #self.te = QtWidgets.QTextEdit(central_widget)
        #grid_layout.addWidget( self.te, 5, 0)

        #exit_action = QtWidgets.QAction("&Exit", self)
        #exit_action.setShortcut('Ctrl+Q')
        #exit_action.triggered.connect(QtWidgets.qApp.quit)
        #file_menu = self.menuBar()
        #file_menu.addAction(exit_action)

        self.currentfid = None
        self.syncapi = SyncthingAPI(self)
        self.fs = FileSystem()

        self.readSettings()
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel");
        settings.beginGroup("Syncthing");
        self.leURL.setText( settings.value("apiurl", self.syncapi.api_url_base))
        self.leKey.setText( settings.value("apikey", "None"))
        settings.endGroup();
        self.syncapi.api_url_base = self.leURL.text()
        self.syncapi.api_token = self.leKey.text()
        self.syncapi.startSession()


    def btGetClicked(self):
        self.setCursor(QtCore.Qt.WaitCursor)
        logger.info("Button get clicked")
        try:
            self.lver.setText(self.syncapi.getVersion())
            self.syncapi.clearCache()
            d = self.syncapi.getFoldersDict()
            self.foldsdict = d
            self.cbfolder.blockSignals(True)
            self.cbfolder.clear()
            for k in d.keys():
                self.cbfolder.addItem(d[k]['label'], k)
            index = self.cbfolder.findText(self.leRestoreFolder())
            index = 0 if index < 0 else index
            self.cbfolder.setCurrentIndex(index)
            self.cbfolder.blockSignals(False)
        except Exception:
            QtWidgets.QMessageBox.warning(self, "Connection error", "Wrong url or API key")
        finally:
            self.folderSelected(index)
            self.unsetCursor()

    def btSubmitClicked(self):
        self.setCursor(QtCore.Qt.WaitCursor)
        logger.info("Button submit clicked")
        if self.currentfid is not None:
            nl = self.tm.checkedStatePathList() #new list
            pl = self.tm.checkedStatePathList(state = QtCore.Qt.PartiallyChecked)
            cl = self.tm.changedPathList() #changed list
            il = self.syncapi.getIgnoreSelective(self.currentfid) #ignore list
            newignores = self.buildNewIgnoreList(cl, nl, pl, il)
            if QtWidgets.QMessageBox.question( self, "Submit changes", "Are you sure?") == QtWidgets.QMessageBox.Yes:
                logger.info("Changes accepted")
                self.syncapi.setIgnoreSelective(self.currentfid, newignores)
            else:
                logger.info("Changes rejected")
        self.unsetCursor()

    def writeSettings(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("MainWindow")
        settings.setValue("size", self.size())
        settings.setValue("pos", self.pos())
        settings.endGroup()

    def readSettings(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("MainWindow")
        self.resize(settings.value("size", QtCore.QSize(350, 350)))
        self.move(settings.value("pos", QtCore.QPoint(200, 200)))
        settings.endGroup()

    def leSaveKeyAPI(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("Syncthing")
        settings.setValue("apikey", self.leKey.text())
        settings.endGroup()
        self.syncapi.api_token = self.leKey.text()
        self.syncapi.startSession()

    def leRestoreKeyAPI(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("Syncthing")
        self.leKey.setText( settings.value("apikey", "None"))
        settings.endGroup()

    def btShowKeyToggled(self, visible):
        # toggle the API key visibility, the key itself is not changed
        self.leKey.setEchoMode(QtWidgets.QLineEdit.Normal if visible else QtWidgets.QLineEdit.Password)
        self.btShowKey.setText("Hide" if visible else "Show")

    def leSaveURL(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("Syncthing")
        settings.setValue("apiurl", self.leURL.text())
        settings.endGroup()
        self.syncapi.api_url_base = self.leURL.text()
        self.syncapi.startSession()

    def leRestoreURL(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("Syncthing")
        self.leURL.setText( settings.value("apiurl", "None"))
        settings.endGroup()

    def leSaveFolder(self, fname):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("Syncthing")
        settings.setValue("folder", fname)
        settings.endGroup()

    def leRestoreFolder(self):
        settings = QtCore.QSettings("Syncthing-PySelective", "pysel")
        settings.beginGroup("Syncthing")
        fname = settings.value("folder", "")
        settings.endGroup()
        return fname

    def closeEvent(self, event):
        self.writeSettings()
        event.accept()

    def folderSelected(self, index):
        if index < 0: #avoid signal from empty box
            return

        self.setCursor(QtCore.Qt.WaitCursor)
        fid = self.cbfolder.itemData(index)
        self.currentfid = fid
        logger.info("Folder with fid {0} selected".format(fid))
        logger.info("Path is {}".format(self.foldsdict[fid]['path']))
        l = self.syncapi.browseFolderPartial(fid)
        logger.debug("Items: {}".format(l))
        self.syncapi.extendFileInfo(self.currentfid, l)
        logger.debug("Extended items: {}".format(l))
        self.fs.extendByLocal(l, self.foldsdict[fid]['path'])
        logger.debug("Extended and local items: {}".format(l))
        self.syncapi.extendDirSizes(l)
        logger.debug("Dir sizes updated")
        self.tm = TreeModel(l, self.tv)
        self.tv.setModel(self.tm)
        self.tv.resizeColumnToContents(0)
        self.leSaveFolder(self.cbfolder.itemText(index))
        self.unsetCursor()

    def updateSectionInfo(self, index):
        self.setCursor(QtCore.Qt.WaitCursor)
        logger.info("Try update section {0}".format(self.tm.data(index, QtCore.Qt.DisplayRole)))
        l = self.tm.rowNamesList(index)
        logger.debug("Items: {}".format(l))
        self.syncapi.extendFileInfo(self.currentfid, l, self.tm.fullItemName(self.tm.getItem(index)),
            self.tm.getItem(index).getSyncState())
        logger.debug("Extended items: {}".format(l))
        self.fs.extendByLocal(l, os.path.join(
            self.foldsdict[self.currentfid]['path'], self.tm.fullItemName(self.tm.getItem(index))),
            self.tm.getItem(index).getSyncState())
        logger.debug("Extended and local items: {}".format(l))
        d = self.syncapi.extendDirSizes(l)
        logger.debug("Dir sizes updated")
        self.tm.updateBranchSize(index, d)
        self.tm.updateSubSection(index, l)
        self.tv.resizeColumnToContents(0)
        self.unsetCursor()

    def buildNewIgnoreList(self, changedlist, checkedlist, partiallist, ignorelist):
        logger.debug("Changed list:\n{0}".format(changedlist))
        logger.debug("Checked list:\n{0}".format(checkedlist))
        logger.debug("Partially checked list:\n{0}".format(partiallist))
        logger.debug("Initial ignores:\n{0}".format(ignorelist))

        # clean lists
        # v is a plain path, ev is its escaped form as it appears in the ignore list
        for v in changedlist:
            ev = escapeIgnorePath(v)
            # clear exact matching
            if ('!' + ev) in ignorelist:
                ignorelist.remove('!' + ev)
            # clear ignore (valid for partially synced dirs)
            if (ev + '/**') in ignorelist:
                ignorelist.remove(ev + '/**')
            # remove subitems if parent is not partially checked
            # add / to be sure that compare with subdirs
            if (v in checkedlist) or (v not in partiallist):
                for i in ignorelist[:]:
                    if (i.startswith(ev + '/') and i != ev) or i.startswith('!' + ev + '/'):
                        ignorelist.remove(i)
                for c in checkedlist[:]:
                    if (c.startswith(v + '/') and c != v) or c.startswith('!' + v + '/'):
                        checkedlist.remove(c)
        logger.debug("Result of clean:\n{0}".format(ignorelist))

        # exclude item from ignore if checked
        for v in changedlist:
            if v in checkedlist:
                ignorelist.insert(0, '!' + escapeIgnorePath(v))
        logger.debug("Result of exclude:\n{0}".format(ignorelist))

        # hack to sync parent folder, seems could be skipped for versions above 1.5
        # IMPORTANT: but it is useful to keep dirs partially synced and available for other devices
        # and preserve database self-consistent.
        # See https://github.com/syncthing/syncthing/issues/9443 for details.
        if True: # self.syncapi.api_version < self.syncapi.verStr2Num("1.6.0"):
            for v in changedlist:
                if v in partiallist:
                    ev = escapeIgnorePath(v)
                    ignorelist.append(ev + '/**')
                    ignorelist.append('!' + ev)
            logger.debug("Result of hack:\n{0}".format(ignorelist))

        # TODO remove items ignored globally

        while ignorelist.count(''):
            ignorelist.remove('')

        logger.debug("Resulted ignores:\n{0}".format(ignorelist))
        return ignorelist

    def contextMenuEvent(self, e):
        logger.debug("Context menu event at position {} with {} selected rows".format(e.pos(), len(self.tv.selectionModel().selectedRows())))
        if len(self.tv.selectionModel().selectedRows()) > 0:
            item = self.tm.getItem(self.tv.selectionModel().currentIndex())
            if item.getSyncState() == iprop.SyncState.newlocal or \
                    item.getSyncState() == iprop.SyncState.conflict or \
                    item.getSyncState() == iprop.SyncState.exists or \
                    item.getSyncState() == iprop.SyncState.globalignore:
                self.rmAct.setEnabled(True)
            else:
                self.rmAct.setEnabled(False)
            self.cm.popup(e.globalPos())

    def actInfo(self):
        'returns file info json string'
        item = self.tm.getItem(self.tv.selectionModel().currentIndex())
        path = self.tm.fullItemName(item)
        d1 = self.syncapi.getFileInfoExtended( self.currentfid, path)
        d2 = item.toDict()
        s1 = json.dumps(d1, indent=4)
        s2 = json.dumps(d2, indent=4)
        msgBox = QtWidgets.QMessageBox()
        msgBox.setWindowTitle("File info")
        msgBox.setText(path)
        msgBox.setInformativeText("Database:\n{}\n\nLocal:\n{}".format(s1, s2))
        msgBox.exec()

    def actRemove(self):
        'remove selected path completely'
        index = self.tv.selectionModel().currentIndex()
        item = self.tm.getItem(index)
        path = self.tm.fullItemName(item)
        path = os.path.join( self.foldsdict[self.currentfid]['path'], path)
        logger.debug("Remove the path {}".format(path))
        try:
            if os.path.isfile(path):
                os.remove(path)
            else:
                shutil.rmtree(path)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Remove path error", "Path: {}\n\n{}".format(path, e))
        self.updateSectionInfo(self.tm.parent(index))
