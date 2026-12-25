from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel

class AdvantageBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("class", "bg-neutral-800 border border-neutral-700 rounded-full h-[18px]")

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)

        self.white_bar = QFrame(self)
        self.white_bar.setProperty("class", "bg-neutral-100 border border-neutral-100 rounded-full h-[18px]")

        self.black_bar = QFrame(self)
        self.black_bar.setProperty("class", "bg-transparent")

        self._layout.addWidget(self.white_bar, 50)
        self._layout.addWidget(self.black_bar, 50)

        self.label = QLabel("50.0%", self)
        self.label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.label.setStyleSheet("background: transparent; font-size: 11px; font-weight: 600; color: #171717; padding: 0 8px;")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.label.setGeometry(self.rect())

    def set_value(self, win_pct: float, eval_text: str = None):
        white = max(0, min(100, round(win_pct)))
        self._layout.setStretch(0, white)
        self._layout.setStretch(1, 100 - white)

        if win_pct >= 50.0:
            texto = eval_text if eval_text else f"{win_pct:.1f}%"
            self.label.setText(texto)
            self.label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            self.label.setStyleSheet("background: transparent; font-size: 11px; font-weight: 600; color: #171717; padding: 0 8px;")
        else:
            texto = eval_text if eval_text else f"{100.0 - win_pct:.1f}%"
            self.label.setText(texto)
            self.label.setAlignment(Qt.AlignVCenter | Qt.AlignRight)
            self.label.setStyleSheet("background: transparent; font-size: 11px; font-weight: 600; color: #f5f5f5; padding: 0 8px;")
