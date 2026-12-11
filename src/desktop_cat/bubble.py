"""Kedinin üstünde beliren konuşma baloncuğu (mola hatırlatması)."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

PAD, TAIL = 10, 8


class Bubble(QWidget):
    def __init__(self, text: str, hint: str = ""):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.text, self.hint = text, hint
        self._font = QFont("Segoe UI", 11, QFont.Bold)
        self._hint_font = QFont("Segoe UI", 8)
        fm, hm = QFontMetrics(self._font), QFontMetrics(self._hint_font)
        w = max(fm.horizontalAdvance(text), hm.horizontalAdvance(hint)) + 2 * PAD
        h = fm.height() + (hm.height() if hint else 0) + 2 * PAD - 4
        self.setFixedSize(w, h + TAIL)

    def place_above(self, cx: float, top: float) -> None:
        self.move(int(cx - self.width() / 2), int(top - self.height()))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height() - TAIL
        path = QPainterPath()
        path.addRoundedRect(QRectF(1, 1, w - 2, h - 2), 9, 9)
        tail = QPainterPath()
        tail.moveTo(w / 2 - 7, h - 2)
        tail.lineTo(w / 2, h + TAIL - 1)
        tail.lineTo(w / 2 + 7, h - 2)
        path = path.united(tail)
        p.setPen(QPen(QColor("#2a1a14"), 2))
        p.setBrush(QColor("#fff8ec"))
        p.drawPath(path)
        p.setPen(QColor("#2a1a14"))
        p.setFont(self._font)
        fm = QFontMetrics(self._font)
        p.drawText(QRectF(0, PAD - 3, w, fm.height()), Qt.AlignHCenter, self.text)
        if self.hint:
            p.setFont(self._hint_font)
            p.setPen(QColor("#7a6a5a"))
            p.drawText(QRectF(0, PAD - 3 + fm.height(), w, h), Qt.AlignHCenter, self.hint)
        p.end()
