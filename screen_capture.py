import os
from typing import Optional

import mss
from PIL import Image
from PySide6 import QtCore, QtGui, QtWidgets


class ScreenCaptureOverlay(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)
        self.setModal(True)

        self.start_pos: Optional[QtCore.QPoint] = None
        self.end_pos: Optional[QtCore.QPoint] = None
        self.is_selecting = False

        self._setup_fullscreen()

    def _setup_fullscreen(self):
        screen = QtWidgets.QApplication.primaryScreen()
        if screen:
            geometry = screen.geometry()
            self.setGeometry(geometry)
            self.screen_geometry = geometry

    def showEvent(self, event: QtGui.QShowEvent):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()

    def paintEvent(self, event: QtGui.QPaintEvent):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QtGui.QColor(0, 0, 0, 160))

        if self.is_selecting and self.start_pos and self.end_pos:
            rect = QtCore.QRect(self.start_pos, self.end_pos).normalized()
            painter.fillRect(rect, QtCore.Qt.GlobalColor.transparent)
            painter.setPen(QtGui.QPen(QtGui.QColor(33, 150, 243), 2))
            painter.drawRect(rect)

            painter.fillRect(
                rect.adjusted(2, 2, -2, -2), QtGui.QColor(0, 0, 0, 80)
            )

            text = f"{rect.width()} x {rect.height()}"
            font = painter.font()
            font.setPixelSize(14)
            painter.setFont(font)

            text_rect = QtCore.QRect(rect.x(), rect.y() - 30, 100, 25)
            painter.setPen(QtGui.QColor(33, 150, 243))
            painter.drawText(text_rect, QtCore.Qt.AlignmentFlag.AlignLeft, text)

    def mousePressEvent(self, event: QtGui.QMouseEvent):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.start_pos = event.pos()
            self.end_pos = event.pos()
            self.is_selecting = True
            self.update()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent):
        if self.is_selecting:
            self.end_pos = event.pos()
            self.update()

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent):
        if (
            event.button() == QtCore.Qt.MouseButton.LeftButton
            and self.is_selecting
            and self.start_pos
            and self.end_pos
        ):
            rect = QtCore.QRect(self.start_pos, self.end_pos).normalized()
            if rect.width() > 5 and rect.height() > 5:
                self.capture_region(rect)
            else:
                self.reject()

    def keyPressEvent(self, event: QtGui.QKeyEvent):
        if event.key() == QtCore.Qt.Key.Key_Escape:
            self.reject()

    def capture_region(self, rect: QtCore.QRect):
        self.close()

        with mss.mss() as sct:
            monitor = {
                "left": rect.x(),
                "top": rect.y(),
                "width": rect.width(),
                "height": rect.height()
            }
            sct_img = sct.grab(monitor)
            result_image = Image.frombytes("RGB", sct_img.size, sct_img.rgb)

        self.capture_done.emit(result_image)

    capture_done = QtCore.Signal(object)
