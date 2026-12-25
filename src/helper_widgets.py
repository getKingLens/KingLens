from PyQt5.QtWidgets import QFrame, QHBoxLayout

class AdvantageBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("class", "bg-neutral-800 border border-neutral-700 rounded-md h-[18px]")

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)

        self.white_bar = QFrame(self)
        self.white_bar.setProperty("class", "bg-neutral-100 border border-neutral-100 rounded-[5px]")

        self.black_bar = QFrame(self)
        self.black_bar.setProperty("class", "bg-transparent")

        self._layout.addWidget(self.white_bar, 50)
        self._layout.addWidget(self.black_bar, 50)

    def set_value(self, win_pct: float):
        white = max(0, min(100, round(win_pct)))
        self._layout.setStretch(0, white)
        self._layout.setStretch(1, 100 - white)
