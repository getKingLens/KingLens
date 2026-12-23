import itertools
import re

from PyQt5.QtCore import QEasingCurve, QEvent, QObject, QPointF, Qt, QTimer, QVariantAnimation
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QGraphicsOpacityEffect, QWidget

_PROPS = ("background-color", "color", "border-color")
_RULE = re.compile(r'\[class~="([^"]*)"\](?::(\w+))?\s*\{([^}]*)\}')
_EASES = {"ease-in": (0.4, 0, 1, 1), "ease-out": (0, 0, 0.2, 1), "ease-in-out": (0.4, 0, 0.2, 1)}
_EVENTS = {QEvent.Show, QEvent.Enter, QEvent.Leave, QEvent.MouseButtonPress,
           QEvent.MouseButtonRelease, QEvent.FocusIn, QEvent.FocusOut, QEvent.EnabledChange}
_ids = itertools.count(1)


def _bezier(x1, y1, x2, y2):
    curve = QEasingCurve(QEasingCurve.BezierSpline)
    curve.addCubicBezierSegment(QPointF(x1, y1), QPointF(x2, y2), QPointF(1, 1))
    return curve


def _color(text):
    m = re.fullmatch(r"rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*(\d+))?\)", text)
    if m:
        return QColor(*(int(v) for v in m.groups() if v is not None))
    return QColor(0, 0, 0, 0) if text == "transparent" else QColor(text)


def _mix(a, b, t):
    if a.alpha() == 0:
        a = QColor(b.red(), b.green(), b.blue(), 0)
    if b.alpha() == 0:
        b = QColor(a.red(), a.green(), a.blue(), 0)
    channels = zip(a.getRgb(), b.getRgb())
    return QColor(*(max(0, min(255, round(x + (y - x) * t))) for x, y in channels))


def _time(tokens, name, default):
    for token in tokens:
        m = re.fullmatch(name + r"-\[?(\d*\.?\d+)(ms|s)?\]?", token)
        if m:
            return int(float(m[1]) * (1000 if m[2] == "s" else 1))
    return default


class _Transition(QObject):
    def __init__(self, widget, manager):
        super().__init__(widget)
        self.widget, self.manager = widget, manager
        self.hover = self.down = False
        self.current, self.start, self.target = {}, {}, {}
        self.id = str(next(_ids))
        widget.setProperty("twm", self.id)

        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.valueChanged.connect(self.frame)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.anim.start)

    def colors(self):
        widget = self.widget
        tokens = set(str(widget.property("class") or "").split())
        active = {None}
        if not widget.isEnabled():
            active.add("disabled")
        else:
            if self.hover:
                active.add("hover")
            if self.down:
                active.add("pressed")
            if widget.hasFocus():
                active.add("focus")

        text = widget.palette().color(QPalette.Active, widget.foregroundRole())
        result = {"background-color": QColor(0, 0, 0, 0), "color": text,
                  "border-color": QColor(0, 0, 0, 0)}
        used = set()
        for token, state, props in self.manager.rules():
            if token in tokens:
                used.update(props)
                if state in active:
                    result.update(props)
        return {k: v for k, v in result.items() if k in used}

    def update(self, instant=False):
        tokens = str(self.widget.property("class") or "").split()
        target = self.colors()
        if target == self.target and not instant:
            return
        self.anim.stop()
        self.timer.stop()
        self.target = target
        self.start = {k: self.current.get(k, v) for k, v in target.items()}

        duration = _time(tokens, "duration", 150)
        if instant or duration <= 0 or "transition-none" in tokens:
            self.frame(1.0)
            return
        curve = QEasingCurve(QEasingCurve.Linear) if "ease-linear" in tokens else _bezier(
            *next((_EASES[t] for t in tokens if t in _EASES), _EASES["ease-in-out"]))
        self.anim.setEasingCurve(curve)
        self.anim.setDuration(duration)
        self.frame(0.0)  # segura a cor antiga durante o delay
        self.timer.start(_time(tokens, "delay", 0))

    def frame(self, t):
        if not self.target:
            return
        self.current = {k: _mix(self.start[k], v, float(t)) for k, v in self.target.items()}
        body = " ".join("{}: rgba({}, {}, {}, {});".format(k, *c.getRgb())
                        for k, c in self.current.items())
        self.widget.setStyleSheet(f'[twm="{self.id}"] {{ {body} }}')


class _Motion(QObject):
    def __init__(self, app):
        super().__init__(app)
        self.app, self.css, self.parsed = app, None, []

    def rules(self):
        css = self.app.styleSheet()
        if css != self.css:  # recarrega se o .qtcss mudar
            self.css, self.parsed = css, []
            for token, state, body in _RULE.findall(css):
                props = {}
                for line in body.split(";"):
                    key, _, value = line.partition(":")
                    if key.strip() in _PROPS:
                        props[key.strip()] = _color(value.strip())
                if props:
                    self.parsed.append((token, state or None, props))
        return self.parsed

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind not in _EVENTS or not isinstance(obj, QWidget):
            return False
        tokens = str(obj.property("class") or "").split()
        if not tokens:
            return False

        if kind == QEvent.Show and "animate-pulse" in tokens:
            self.pulse(obj)

        if any(t in ("transition", "transition-all", "transition-colors", "transition-none")
               for t in tokens):
            item = getattr(obj, "_twm", None)
            if item is None:
                item = obj._twm = _Transition(obj, self)
            if kind == QEvent.Enter:
                item.hover = True
            elif kind == QEvent.Leave:
                item.hover = item.down = False
            elif kind == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                item.down = True
            elif kind == QEvent.MouseButtonRelease:
                item.down = False
            item.update(instant=kind == QEvent.Show)
        return False

    def pulse(self, widget):
        if getattr(widget, "_twm_pulse", None) is not None:
            return
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        anim = widget._twm_pulse = QVariantAnimation(effect)
        anim.setStartValue(1.0)
        anim.setKeyValueAt(0.5, 0.5)
        anim.setEndValue(1.0)
        anim.setDuration(2000)
        anim.setEasingCurve(_bezier(0.4, 0, 0.6, 1))
        anim.setLoopCount(-1)
        anim.valueChanged.connect(effect.setOpacity)
        anim.start()


def motion(app):
    manager = _Motion(app)
    app.installEventFilter(manager)
    return manager
