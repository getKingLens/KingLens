import json

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QCheckBox, QColorDialog, QDialog, QDoubleSpinBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QVBoxLayout
)

KEY = "move_labels"

DEFAULT_LABELS = [
    {"name": "Best", "symbol": "★", "min_accuracy": 0, "best_only": True, "color": "#22c55e"},
    {"name": "Excellent", "symbol": "!", "min_accuracy": 95, "best_only": False, "color": "#10b981"},
    {"name": "Good", "symbol": "✓", "min_accuracy": 80, "best_only": False, "color": "#60a5fa"},
    {"name": "Inaccuracy", "symbol": "?!", "min_accuracy": 60, "best_only": False, "color": "#facc15"},
    {"name": "Mistake", "symbol": "?", "min_accuracy": 35, "best_only": False, "color": "#f97316"},
    {"name": "Blunder", "symbol": "??", "min_accuracy": 0, "best_only": False, "color": "#ef4444"},
]


def load_labels():
    raw = QSettings("JProMi", "KingLens").value(KEY, "", type=str)
    try:
        labels = json.loads(raw)
        # completa campos que faltarem
        return [{**DEFAULT_LABELS[-1], **item} for item in labels]
    except (ValueError, TypeError):  # nunca salvo, ou JSON estragado
        return [dict(item) for item in DEFAULT_LABELS]


def save_labels(labels):
    QSettings("JProMi", "KingLens").setValue(KEY, json.dumps(labels))


def classify(accuracy, is_best, labels):
    if is_best:
        for label in labels:
            if label["best_only"]:
                return label
    ranges = [l for l in labels if not l["best_only"]]
    for label in sorted(ranges, key=lambda l: l["min_accuracy"], reverse=True):
        if accuracy >= label["min_accuracy"]:
            return label
    return None


class ClassificationLabel(QLabel):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTextFormat(Qt.PlainText)

    def show_result(self, accuracy, is_best):
        label = classify(accuracy, is_best, load_labels())
        if label is None:
            self.setStyleSheet("color: #a3a3a3;")
            self.setText("Unclassified")
            return
        self.setStyleSheet(f"color: {label['color']}; font-size: 20px; font-weight: bold;")
        self.setText(f"{label['symbol']}  {label['name']}")


_STYLE = """
QDialog { background: #171717; }
QLabel, QCheckBox { color: #f5f5f5; }
QListWidget, QLineEdit, QDoubleSpinBox {
    background: #262626; color: #f5f5f5; border: 1px solid #404040;
    border-radius: 6px; padding: 4px;
}
QListWidget::item:selected { background: #404040; }
QPushButton {
    background: #404040; color: #ffffff; border: none;
    border-radius: 6px; padding: 6px 14px;
}
QPushButton:hover { background: #525252; }
"""


class LabelsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Move Classifications")
        self.setStyleSheet(_STYLE)
        self.resize(560, 360)
        self.labels = load_labels()
        self._loading = False

        self.list = QListWidget()
        self.name = QLineEdit()
        self.symbol = QLineEdit()
        self.symbol.setMaxLength(4)
        self.minimum = QDoubleSpinBox()
        self.minimum.setRange(0, 100)
        self.minimum.setSuffix(" %")
        self.best_only = QCheckBox("Only the engine's best move")
        self.color = self._button("", self.pick_color)

        form = QFormLayout()
        form.addRow("Name", self.name)
        form.addRow("Symbol", self.symbol)
        form.addRow("Min. accuracy", self.minimum)
        form.addRow("", self.best_only)
        form.addRow("Color", self.color)

        middle = QHBoxLayout()
        middle.addWidget(self.list)
        middle.addLayout(form)

        bottom = QHBoxLayout()
        bottom.addWidget(self._button("Add", self.add))
        bottom.addWidget(self._button("Remove", self.remove))
        bottom.addWidget(self._button("Restore defaults", self.restore))
        bottom.addStretch()
        bottom.addWidget(self._button("Cancel", self.reject))
        bottom.addWidget(self._button("Save", self.save))

        layout = QVBoxLayout(self)
        layout.addLayout(middle)
        layout.addLayout(bottom)

        self.list.currentRowChanged.connect(self.show_item)
        self.name.textEdited.connect(self.edit_item)
        self.symbol.textEdited.connect(self.edit_item)
        self.minimum.valueChanged.connect(self.edit_item)
        self.best_only.toggled.connect(self.edit_item)
        self.fill(0)

    def _button(self, text, action):
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(lambda _: action())
        return button

    def fill(self, row):
        self.list.blockSignals(True)
        self.list.clear()
        for label in self.labels:
            self.list.addItem("")
            self.paint_item(self.list.count() - 1, label)
        self.list.blockSignals(False)
        row = min(row, len(self.labels) - 1)
        self.list.setCurrentRow(row)
        self.show_item(row)

    def paint_item(self, row, label):
        item = self.list.item(row)
        item.setText(f"{label['symbol']}  {label['name']}")
        item.setForeground(QColor(label["color"]))

    def show_item(self, row):
        enabled = 0 <= row < len(self.labels)
        for widget in (self.name, self.symbol, self.minimum, self.best_only, self.color):
            widget.setEnabled(enabled)
        if not enabled:
            return
        label = self.labels[row]
        self._loading = True
        self.name.setText(label["name"])
        self.symbol.setText(label["symbol"])
        self.minimum.setValue(label["min_accuracy"])
        self.best_only.setChecked(label["best_only"])
        self.minimum.setEnabled(not label["best_only"])
        self.color.setText(label["color"])
        self._loading = False

    def edit_item(self, *_):
        row = self.list.currentRow()
        if self._loading or row < 0:
            return
        label = self.labels[row]
        label.update(name=self.name.text(), symbol=self.symbol.text(),
                     min_accuracy=self.minimum.value(), best_only=self.best_only.isChecked())
        self.minimum.setEnabled(not label["best_only"])
        self.paint_item(row, label)

    def pick_color(self):
        row = self.list.currentRow()
        if row < 0:
            return
        color = QColorDialog.getColor(QColor(self.labels[row]["color"]), self)
        if color.isValid():
            self.labels[row]["color"] = color.name()
            self.color.setText(color.name())
            self.paint_item(row, self.labels[row])

    def add(self):
        self.labels.append({"name": "New label", "symbol": "?", "min_accuracy": 50,
                            "best_only": False, "color": "#a855f7"})
        self.fill(len(self.labels) - 1)

    def remove(self):
        row = self.list.currentRow()
        if row >= 0:
            del self.labels[row]
            self.fill(row)

    def restore(self):
        self.labels = [dict(item) for item in DEFAULT_LABELS]
        self.fill(0)

    def save(self):
        if any(not label["name"].strip() for label in self.labels):
            QMessageBox.warning(self, "Error", "Every classification needs a name.")
            return
        save_labels(self.labels)
        self.accept()
