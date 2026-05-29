import io
import os
import sys
from pathlib import Path
from typing import Optional

from PIL import Image
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt

from ocr_client import OCRClient
from screen_capture import ScreenCaptureOverlay


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_image: Optional[Image.Image] = None
        self.ocr_client = OCRClient()
        self.is_processing = False

        self._init_ui()
        self._apply_theme()
        self._connect_signals()
        self._update_connection_status()

    def _init_ui(self):
        self.setWindowTitle("MyOCR - Image Text Recognition")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)

        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QtWidgets.QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        toolbar_widget = self._create_toolbar()
        main_layout.addWidget(toolbar_widget)

        content_widget = self._create_content_area()
        main_layout.addWidget(content_widget, 1)

        status_widget = self._create_status_bar()
        main_layout.addWidget(status_widget)

    def _create_toolbar(self):
        toolbar = QtWidgets.QWidget()
        toolbar_layout = QtWidgets.QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(12)

        self.capture_btn = QtWidgets.QPushButton("📷 Capture Screen")
        self.capture_btn.setIcon(QtGui.QIcon.fromTheme("camera"))
        self.capture_btn.setMinimumHeight(40)
        self.capture_btn.setStyleSheet(
            "QPushButton { padding: 8px 16px; font-size: 14px; background-color: #2196F3; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #1976D2; }"
        )

        self.open_file_btn = QtWidgets.QPushButton("📁 Open File")
        self.open_file_btn.setIcon(QtGui.QIcon.fromTheme("folder-open"))
        self.open_file_btn.setMinimumHeight(40)
        self.open_file_btn.setStyleSheet(
            "QPushButton { padding: 8px 16px; font-size: 14px; background-color: #424242; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #616161; }"
        )

        self.paste_btn = QtWidgets.QPushButton("📋 Paste")
        self.paste_btn.setIcon(QtGui.QIcon.fromTheme("edit-paste"))
        self.paste_btn.setMinimumHeight(40)
        self.paste_btn.setStyleSheet(
            "QPushButton { padding: 8px 16px; font-size: 14px; background-color: #424242; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #616161; }"
        )

        toolbar_layout.addWidget(self.capture_btn)
        toolbar_layout.addWidget(self.open_file_btn)
        toolbar_layout.addWidget(self.paste_btn)

        toolbar_layout.addSpacing(24)

        server_label = QtWidgets.QLabel("Server:")
        server_label.setStyleSheet("font-size: 14px; color: #B0B0B0;")
        toolbar_layout.addWidget(server_label)

        self.server_combo = QtWidgets.QComboBox()
        self.server_combo.setEditable(True)
        self.server_combo.setMinimumWidth(200)
        self.server_combo.setMinimumHeight(36)
        self.server_combo.addItems(
            [
                "http://localhost:11434",
                "http://127.0.0.1:11434",
            ]
        )
        self.server_combo.setCurrentText("http://localhost:11434")
        self.server_combo.setStyleSheet(
            """
            QComboBox {
                background-color: #2D2D2D;
                color: white;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #2D2D2D;
                color: white;
                selection-background-color: #2196F3;
            }
            """
        )
        toolbar_layout.addWidget(self.server_combo)

        self.connection_indicator = QtWidgets.QLabel("●")
        self.connection_indicator.setStyleSheet(
            "color: #F44336; font-size: 20px; margin-left: 8px;"
        )
        toolbar_layout.addWidget(self.connection_indicator)

        toolbar_layout.addStretch()

        return toolbar

    def _create_content_area(self):
        content_widget = QtWidgets.QWidget()
        content_layout = QtWidgets.QHBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(16)

        image_area = self._create_image_area()
        content_layout.addWidget(image_area, 1)

        result_area = self._create_result_area()
        content_layout.addWidget(result_area, 1)

        return content_widget

    def _create_image_area(self):
        image_widget = QtWidgets.QWidget()
        image_layout = QtWidgets.QVBoxLayout(image_widget)
        image_layout.setContentsMargins(0, 0, 0, 0)

        header_layout = QtWidgets.QHBoxLayout()
        header_label = QtWidgets.QLabel("Image")
        header_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        header_layout.addWidget(header_label)
        image_layout.addLayout(header_layout)

        self.image_scroll = QtWidgets.QScrollArea()
        self.image_scroll.setWidgetResizable(True)
        self.image_scroll.setMinimumHeight(400)
        self.image_scroll.setStyleSheet(
            """
            QScrollArea {
                border: 2px dashed #555555;
                border-radius: 8px;
                background-color: #252525;
            }
            QScrollArea:hover {
                border-color: #2196F3;
            }
            """
        )

        self.image_container = QtWidgets.QLabel()
        self.image_container.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_container.setText(
            "\n\n\nDrop an image here\nor use the toolbar above\n\nSupported: PNG, JPG, BMP, GIF"
        )
        self.image_container.setStyleSheet(
            """
            color: #808080;
            font-size: 16px;
            """
        )
        self.image_container.setMinimumHeight(400)

        self.image_scroll.setWidget(self.image_container)

        self.image_scroll.setAcceptDrops(True)
        self.image_scroll.dragEnterEvent = self._on_drag_enter
        self.image_scroll.dragMoveEvent = self._on_drag_move
        self.image_scroll.dropEvent = self._on_drop

        image_layout.addWidget(self.image_scroll)

        return image_widget

    def _create_result_area(self):
        result_widget = QtWidgets.QWidget()
        result_layout = QtWidgets.QVBoxLayout(result_widget)
        result_layout.setContentsMargins(0, 0, 0, 0)

        header_layout = QtWidgets.QHBoxLayout()
        header_label = QtWidgets.QLabel("Recognized Text")
        header_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        header_layout.addWidget(header_label)

        self.copy_btn = QtWidgets.QPushButton("📋 Copy")
        self.copy_btn.setIcon(QtGui.QIcon.fromTheme("edit-copy"))
        self.copy_btn.setMinimumHeight(32)
        self.copy_btn.setEnabled(False)
        self.copy_btn.setStyleSheet(
            "QPushButton { padding: 4px 12px; font-size: 13px; background-color: #424242; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #616161; } QPushButton:disabled { background-color: #2D2D2D; color: #666666; }"
        )
        header_layout.addWidget(self.copy_btn)

        result_layout.addLayout(header_layout)

        self.result_text = QtWidgets.QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setPlaceholderText(
            "No text recognized yet.\nCapture a screen, open an image, or paste from clipboard."
        )
        self.result_text.setStyleSheet(
            """
            QTextEdit {
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 14px;
                background-color: #2D2D2D;
                color: #FFFFFF;
                border: 1px solid #404040;
                border-radius: 8px;
                padding: 12px;
            }
            """
        )

        result_layout.addWidget(self.result_text)

        return result_widget

    def _create_status_bar(self):
        status_widget = QtWidgets.QWidget()
        status_layout = QtWidgets.QHBoxLayout(status_widget)
        status_layout.setContentsMargins(0, 8, 0, 0)

        self.status_label = QtWidgets.QLabel("Ready")
        self.status_label.setStyleSheet("font-size: 12px; color: #B0B0B0;")
        status_layout.addWidget(self.status_label)

        status_layout.addStretch()

        self.action_label = QtWidgets.QLabel("")
        self.action_label.setStyleSheet("font-size: 12px; color: #808080;")
        status_layout.addWidget(self.action_label)

        return status_widget

    def _apply_theme(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1E1E1E;
            }
            QWidget {
                background-color: #1E1E1E;
                color: #FFFFFF;
            }
            QLabel {
                color: #FFFFFF;
            }
        """)

        palette = QtGui.QPalette()
        palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor(30, 30, 30))
        palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor(255, 255, 255))
        palette.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor(45, 45, 45))
        palette.setColor(QtGui.QPalette.ColorRole.AlternateBase, QtGui.QColor(53, 53, 53))
        palette.setColor(QtGui.QPalette.ColorRole.ToolTipBase, QtGui.QColor(255, 255, 255))
        palette.setColor(QtGui.QPalette.ColorRole.ToolTipText, QtGui.QColor(255, 255, 255))
        palette.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor(255, 255, 255))
        palette.setColor(QtGui.QPalette.ColorRole.Button, QtGui.QColor(53, 53, 53))
        palette.setColor(QtGui.QPalette.ColorRole.ButtonText, QtGui.QColor(255, 255, 255))
        palette.setColor(QtGui.QPalette.ColorRole.BrightText, QtGui.QColor(255, 0, 0))
        palette.setColor(QtGui.QPalette.ColorRole.Link, QtGui.QColor(42, 130, 218))
        palette.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor(33, 150, 243))
        palette.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor(255, 255, 255))

        QtWidgets.QApplication.setPalette(palette)

    def _connect_signals(self):
        self.capture_btn.clicked.connect(self._on_capture_clicked)
        self.open_file_btn.clicked.connect(self._on_open_file_clicked)
        self.paste_btn.clicked.connect(self._on_paste_clicked)
        self.copy_btn.clicked.connect(self._on_copy_clicked)
        self.server_combo.currentTextChanged.connect(self._on_server_changed)

    def _update_connection_status(self):
        is_connected = self.ocr_client.check_connection()
        if is_connected:
            self.connection_indicator.setStyleSheet("color: #4CAF50; font-size: 20px; margin-left: 8px;")
            self.status_label.setText("Connected to server")
        else:
            self.connection_indicator.setStyleSheet("color: #F44336; font-size: 20px; margin-left: 8px;")
            self.status_label.setText("Cannot connect to server - OCR will not work")

    def _set_image(self, image: Image.Image):
        self.current_image = image

        img_copy = image.copy()
        if img_copy.mode != "RGB":
            img_copy = img_copy.convert("RGB")

        img_bytes = io.BytesIO()
        img_copy.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        pixmap = QtGui.QPixmap()
        pixmap.loadFromData(img_bytes.getvalue())

        scaled_pixmap = pixmap.scaled(
            self.image_scroll.width() - 20,
            self.image_scroll.height() - 20,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.image_container.setPixmap(scaled_pixmap)
        self.image_container.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def _process_image(self, image: Image.Image):
        self._set_image(image)
        self.action_label.setText("Processing OCR...")
        self.result_text.setPlainText("")
        self.copy_btn.setEnabled(False)

        def run_ocr():
            try:
                text = self.ocr_client.recognize_text(image)
                self.result_text.setPlainText(text)
                self.copy_btn.setEnabled(bool(text))
                self.action_label.setText("OCR complete" if text else "No text found")
            except Exception as e:
                self.result_text.setPlainText(f"Error: {str(e)}")
                self.action_label.setText("OCR failed")
                self.status_label.setText(f"Error: {str(e)}")

        QtCore.QThreadPool.globalInstance().start(run_ocr)

    def _on_capture_clicked(self):
        self.showMinimized()

        def do_capture():
            overlay = ScreenCaptureOverlay()
            overlay.capture_done.connect(lambda img: self._process_image(img))
            overlay.show()
            overlay.exec()

        QtCore.QTimer.singleShot(200, do_capture)

    def _on_open_file_clicked(self):
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Open Image",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)",
        )

        if file_path:
            try:
                image = Image.open(file_path)
                self._process_image(image)
                self.action_label.setText(f"Loaded: {Path(file_path).name}")
            except Exception as e:
                self.status_label.setText(f"Error loading image: {str(e)}")

    def _on_paste_clicked(self):
        clipboard = QtWidgets.QApplication.clipboard()
        mime_data = clipboard.mimeData()

        if mime_data.hasImage():
            pixmap = clipboard.pixmap()
            if not pixmap.isNull():
                image = pixmap.toImage()
                bytes_io = io.BytesIO()
                image.save(bytes_io, "PNG")
                bytes_io.seek(0)
                img = Image.open(bytes_io)
                self._process_image(img)
                self.action_label.setText("Pasted from clipboard")
                return

        if mime_data.hasText():
            text = clipboard.text()
            if text:
                self.result_text.setPlainText(text)
                self.copy_btn.setEnabled(True)
                self.action_label.setText("Pasted text from clipboard")
                self.status_label.setText("Clipboard contained text (not an image)")
                return

        self.status_label.setText("Clipboard is empty or contains unsupported content")

    def _on_copy_clicked(self):
        text = self.result_text.toPlainText()
        if text:
            clipboard = QtWidgets.QApplication.clipboard()
            clipboard.setText(text)
            self.action_label.setText("Copied to clipboard")

    def _on_server_changed(self, url: str):
        self.ocr_client.set_server_url(url)
        self._update_connection_status()

    def _on_drag_enter(self, event: QtGui.QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def _on_drag_move(self, event: QtGui.QDragMoveEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def _on_drop(self, event: QtGui.QDropEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            for url in event.mimeData().urls():
                file_path = url.toLocalFile()
                if file_path and self._is_image_file(file_path):
                    try:
                        image = Image.open(file_path)
                        self._process_image(image)
                        self.action_label.setText(f"Loaded: {Path(file_path).name}")
                        break
                    except Exception as e:
                        self.status_label.setText(f"Error loading image: {str(e)}")

    def _is_image_file(self, path: str) -> bool:
        ext = Path(path).suffix.lower()
        return ext in [".png", ".jpg", ".jpeg", ".bmp", ".gif"]

    def keyPressEvent(self, event: QtGui.QKeyEvent):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_V:
            self._on_paste_clicked()
        else:
            super().keyPressEvent(event)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
