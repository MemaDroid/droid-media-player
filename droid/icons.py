from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

FG = "#dfe3ea"
ACCENT = "#8b7bff"

_STROKE = 'fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'

_BODIES = {
    "play": '<path d="M8 5v14l11-7z" fill="{c}"/>',
    "pause": '<path d="M6 5h4v14H6zM14 5h4v14h-4z" fill="{c}"/>',
    "stop": '<rect x="6" y="6" width="12" height="12" rx="2" fill="{c}"/>',
    "prev": '<path d="M6 6h2v12H6z" fill="{c}"/><path d="M20 6v12l-9-6z" fill="{c}"/>',
    "next": '<path d="M16 6h2v12h-2z" fill="{c}"/><path d="M4 6v12l9-6z" fill="{c}"/>',
    "volume": '<path d="M3 9v6h4l5 5V4L7 9H3z" fill="{c}"/>'
              '<path d="M15.5 8.5a5 5 0 0 1 0 7M18 6a8.5 8.5 0 0 1 0 12" ' + _STROKE + '/>',
    "mute": '<path d="M3 9v6h4l5 5V4L7 9H3z" fill="{c}"/>'
            '<path d="M16 9.5l5 5M21 9.5l-5 5" ' + _STROKE + '/>',
    "fullscreen": '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" ' + _STROKE + '/>',
    "exitfullscreen": '<path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5" ' + _STROKE + '/>',
    "playlist": '<path d="M4 6h16M4 10h16M4 14h8M4 18h8" ' + _STROKE + '/>'
                '<path d="M15 14.5l6 3.5-6 3.5z" fill="{c}"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" ' + _STROKE + '/>',
    "file": '<path d="M6 3h8l4 4v14H6z" ' + _STROKE + '/><path d="M14 3v4h4" ' + _STROKE + '/>',
    "link": '<path d="M10.5 13.5a4 4 0 0 0 6 .5l2-2a4 4 0 0 0-5.7-5.7l-1.1 1.1'
            'M13.5 10.5a4 4 0 0 0-6-.5l-2 2a4 4 0 0 0 5.7 5.7l1.1-1.1" ' + _STROKE + '/>',
    "camera": '<path d="M4 8h3l2-3h6l2 3h3v11H4z" ' + _STROKE + '/>'
              '<circle cx="12" cy="13" r="3.2" ' + _STROKE + '/>',
    "sliders": '<path d="M4 7h16M4 12h16M4 17h16" ' + _STROKE + '/>'
               '<circle cx="9" cy="7" r="2.2" fill="{c}"/>'
               '<circle cx="15" cy="12" r="2.2" fill="{c}"/>'
               '<circle cx="7" cy="17" r="2.2" fill="{c}"/>',
    "shuffle": '<path d="M3 7h3.5l11 10H21M21 17l-3-3M21 17l-3 3'
               'M3 17h3.5l2.6-2.4M13.9 9.4L17.5 7H21M21 7l-3-3M21 7l-3 3" ' + _STROKE + '/>',
    "repeat": '<path d="M7 7h10v3l4-4-4-4v3H5v6h2zM17 17H7v-3l-4 4 4 4v-3h12v-6h-2z" fill="{c}"/>',
    "repeatone": '<path d="M7 7h10v3l4-4-4-4v3H5v6h2zM17 17H7v-3l-4 4 4 4v-3h12v-6h-2z" fill="{c}"/>'
                 '<text x="12" y="15.5" font-size="9" font-weight="bold" text-anchor="middle" fill="{c}">1</text>',
    "music": '<path d="M9 18V5l12-2v13" ' + _STROKE + '/>'
             '<circle cx="6.5" cy="18" r="2.5" fill="{c}"/>'
             '<circle cx="18.5" cy="16" r="2.5" fill="{c}"/>',
    "trash": '<path d="M5 7h14M9 7V5h6v2M7 7l1 13h8l1-13M10 11v5M14 11v5" ' + _STROKE + '/>',
    "plus": '<path d="M12 5v14M5 12h14" ' + _STROKE + '/>',
    "info": '<circle cx="12" cy="12" r="9" ' + _STROKE + '/>'
            '<path d="M12 11v5" ' + _STROKE + '/><circle cx="12" cy="8" r="1.2" fill="{c}"/>',
    "keyboard": '<rect x="3" y="7" width="18" height="11" rx="2" ' + _STROKE + '/>'
                '<path d="M7 11h.01M11 11h.01M15 11h.01M7 14.5h10" ' + _STROKE + '/>',
}


def _render(svg: str, size: int) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QPixmap.fromImage(image)


def icon(name: str, color: str = FG, size: int = 48) -> QIcon:
    body = _BODIES[name].format(c=color)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
    return QIcon(_render(svg, size))


def pixmap(name: str, color: str = FG, size: int = 48):
    body = _BODIES[name].format(c=color)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
    return _render(svg, size)


def app_icon(size: int = 64) -> QIcon:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#7c5cff"/><stop offset="1" stop-color="#22d3ee"/>'
        '</linearGradient></defs>'
        '<rect x="4" y="4" width="56" height="56" rx="16" fill="url(#g)"/>'
        '<path d="M26 20v24l20-12z" fill="#ffffff"/>'
        '</svg>'
    )
    return QIcon(_render(svg, size))
