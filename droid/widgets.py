from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSlider, QToolTip

from .utils import format_time


class SeekSlider(QSlider):
    """Слайдер перемотки: клик в любую позицию, перетаскивание, подсказка времени."""

    def __init__(self, parent=None) -> None:
        super().__init__(Qt.Horizontal, parent)
        self.setMouseTracking(True)
        self.setRange(0, 0)
        self.setEnabled(False)
        self._dragging = False

    @property
    def dragging(self) -> bool:
        return self._dragging

    def _value_at(self, x: float) -> int:
        span = self.maximum() - self.minimum()
        if span <= 0 or self.width() <= 0:
            return self.minimum()
        ratio = max(0.0, min(1.0, x / self.width()))
        return self.minimum() + round(ratio * span)

    def mousePressEvent(self, ev) -> None:
        if ev.button() == Qt.LeftButton and self.maximum() > self.minimum():
            self._dragging = True
            self.sliderPressed.emit()
            self.setValue(self._value_at(ev.position().x()))
            ev.accept()
        else:
            super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev) -> None:
        if self._dragging:
            self.setValue(self._value_at(ev.position().x()))
            ev.accept()
        else:
            if self.maximum() > self.minimum():
                QToolTip.showText(
                    ev.globalPosition().toPoint(),
                    format_time(self._value_at(ev.position().x())),
                    self,
                )
            super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev) -> None:
        if self._dragging and ev.button() == Qt.LeftButton:
            self._dragging = False
            self.sliderReleased.emit()
            ev.accept()
        else:
            super().mouseReleaseEvent(ev)
