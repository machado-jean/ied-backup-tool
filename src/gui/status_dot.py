"""Status dots drawn by the application, so selection never changes their color."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QStyledItemDelegate

DOT_RADIUS = 5.5
ICON_PIXELS = 12
ICON_SCALE = 3


class StatusDotDelegate(QStyledItemDelegate):
    """Paint a centered dot using the foreground color of the item."""

    def paint(self, painter, option, index) -> None:
        super().paint(painter, option, index)
        color = index.data(Qt.ItemDataRole.ForegroundRole)
        if color is None:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(QPointF(option.rect.center()), DOT_RADIUS, DOT_RADIUS)
        painter.restore()


def status_dot_icon(color: str) -> QIcon:
    """Return the same dot as a small, sharp button icon."""

    pixmap = QPixmap(QSize(ICON_PIXELS, ICON_PIXELS) * ICON_SCALE)
    pixmap.setDevicePixelRatio(ICON_SCALE)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    center = ICON_PIXELS / 2
    painter.drawEllipse(QPointF(center, center), center - 1, center - 1)
    painter.end()
    return QIcon(pixmap)
