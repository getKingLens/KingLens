from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QFileDialog, QStackedWidget, 
    QComboBox, QPushButton, QWidget, QLineEdit, QHBoxLayout,
    QMessageBox, QLabel
)
from PyQt5.QtCore import QSettings, Qt
from sys import platform as sys_platform
from pathlib import Path
import json
import os
import chess.engine
from move_labels import LabelsDialog

class ConfigWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.setWindowTitle("Preferences")
        self.setProperty("class", "bg-neutral-900")
        self.resize(400, 200)
        
        self.settings = QSettings("JProMi", "KingLens")

        raw_engines = self.settings.value("engines", "[]", type=str)
        self.engines = json.loads(raw_engines)

        self.last_engine = self.settings.value("last_engine", "", type=str)

        dialog_layout = QVBoxLayout(self)
        self.stack = QStackedWidget()
        dialog_layout.addWidget(self.stack)

        princ = QWidget()
        main = QVBoxLayout(princ)

        preferences_text = QLabel("Preferences")
        preferences_text.setProperty("class", "text-white font-bold")
        preferences_text.setAlignment(Qt.AlignCenter)

        preferences_text.setContentsMargins(0, 5, 0, 20)

        self.choose_engine_cont = QHBoxLayout()
        self.choose_engine = QComboBox()
        self.choose_engine.setProperty("class", "text-white bg-neutral-800")
        self.choose_engine.addItems([engine["name"] for engine in self.engines])
        if self.last_engine:
            self.choose_engine.setCurrentText(self.last_engine)

        create_engine = QPushButton("Create Engine")
        create_engine.setProperty("class", "text-white")
        create_engine.clicked.connect(lambda: self.stack.setCurrentIndex(1))

        self.choose_engine_cont.addWidget(self.choose_engine)
        self.choose_engine_cont.addWidget(create_engine)
        self.choose_engine_cont.addStretch()

        ok_button = QPushButton("Ok")
        ok_button.clicked.connect(self.save)

        labels_button = QPushButton("Manage Classifications")
        labels_button.clicked.connect(lambda _: LabelsDialog(self).exec_())

        main.addWidget(preferences_text)
        main.addWidget(labels_button)
        main.addLayout(self.choose_engine_cont)
        main.addStretch()
        main.addWidget(ok_button)

        engine_menu = QWidget()
        princ_engine = QVBoxLayout(engine_menu)

        self.engine_name = QLineEdit()
        self.engine_name.setPlaceholderText("My Engine...")

        self.engine_path_viewer = QHBoxLayout()
        self.engine_path_viewer_button = QPushButton("Browse")
        self.engine_path_viewer_button.clicked.connect(self.open_engine_dialog)
        self.engine_path_viewer_text = QLineEdit()

        self.engine_path_viewer.addWidget(self.engine_path_viewer_button)
        self.engine_path_viewer.addWidget(self.engine_path_viewer_text)

        self.engine_path = None

        engine_confirm_button = QPushButton("Confirm")
        engine_confirm_button.clicked.connect(self.add_engine)
        engine_cancel_button = QPushButton("Cancel")
        engine_cancel_button.clicked.connect(lambda: self.stack.setCurrentIndex(0))

        botoes_layout = QHBoxLayout()
        botoes_layout.addWidget(engine_cancel_button)
        botoes_layout.addWidget(engine_confirm_button)

        princ_engine.addWidget(self.engine_name, alignment=Qt.AlignLeft)
        princ_engine.addLayout(self.engine_path_viewer)
        princ_engine.addStretch()
        princ_engine.addLayout(botoes_layout)

        self.stack.addWidget(princ)
        self.stack.addWidget(engine_menu)

    def open_engine_dialog(self):
        if sys_platform == "win32":
            files = "Executables (*.exe);;All Files (*)"
        else:
            files = "All Files (*)"

        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Select Engine",
            "",
            files
        )

        if caminho:
            self.engine_path = caminho
            self.engine_path_viewer_text.setText(caminho)

    def add_engine(self):
        nome = self.engine_name.text().strip()
        caminho = self.engine_path_viewer_text.text().strip()
        arquivo = Path(caminho)

        if not nome or not arquivo.is_file():
            QMessageBox.warning(self, "Error", "Write a name and/or select a valid file.")
            return

        if not os.access(arquivo, os.X_OK):
            QMessageBox.warning(self, "Error", "The file is not an executable.")
            return

        try:
            engine = chess.engine.SimpleEngine.popen_uci(str(arquivo))
            engine.quit()
        except Exception:
            QMessageBox.warning(self, "Error", "The file is not a valid chess engine UCI.")
            return

        self.engines.append({"name": nome, "path": str(arquivo)})
        self.settings.setValue("engines", json.dumps(self.engines))

        self.choose_engine.addItem(nome)
        self.choose_engine.setCurrentText(nome)
        self.engine_name.clear()
        self.engine_path_viewer_text.clear()
        self.engine_path = None
        self.stack.setCurrentIndex(0)
    
    def save(self):
        self.settings.setValue("last_engine", self.choose_engine.currentText())
        self.accept()
