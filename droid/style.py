STYLESHEET = """
* { outline: none; }

QMainWindow, QWidget {
    background-color: #0f1117;
    color: #dfe3ea;
    font-family: "Segoe UI";
    font-size: 10pt;
}

QToolTip {
    background-color: #1c2130;
    color: #dfe3ea;
    border: 1px solid #2c3347;
    padding: 4px 8px;
    border-radius: 4px;
}

/* ---------- Верхняя панель ---------- */
#TopBar {
    background-color: #12151d;
    border-bottom: 1px solid #1e2330;
}
#AppTitle {
    font-size: 12pt;
    font-weight: 600;
    color: #ffffff;
}
#MediaTitle {
    color: #9aa3b5;
    font-size: 10pt;
}

/* ---------- Кнопки ---------- */
QToolButton {
    background: transparent;
    border: none;
    border-radius: 8px;
    padding: 6px;
    color: #dfe3ea;
}
QToolButton:hover { background-color: #232838; }
QToolButton:pressed { background-color: #2c3347; }
QToolButton:checked { background-color: #262b3d; }
QToolButton::menu-indicator { image: none; }

#SpeedButton {
    font-weight: 600;
    color: #9aa3b5;
    padding: 6px 10px;
}
#SpeedButton:hover { color: #ffffff; }

#PlayButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #7c5cff, stop:1 #22d3ee);
    border: none;
    border-radius: 23px;
    min-width: 46px; max-width: 46px;
    min-height: 46px; max-height: 46px;
}
#PlayButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #8b7bff, stop:1 #38dcf5);
}
#PlayButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #6a4ce8, stop:1 #1cb8d4);
}

/* ---------- Нижняя панель ---------- */
#Controls {
    background-color: #12151d;
    border-top: 1px solid #1e2330;
}
#TimeLabel {
    color: #9aa3b5;
    font-size: 9.5pt;
    min-width: 52px;
}

/* ---------- Слайдеры ---------- */
QSlider::groove:horizontal {
    height: 6px;
    border-radius: 3px;
    background: #262b3d;
}
QSlider::sub-page:horizontal {
    border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #7c5cff, stop:1 #22d3ee);
}
QSlider::handle:horizontal {
    width: 14px; height: 14px;
    margin: -4px 0;
    border-radius: 7px;
    background: #ffffff;
}
QSlider::handle:horizontal:hover { background: #e6e9ff; }
QSlider:disabled::groove:horizontal { background: #1a1e2b; }
QSlider:disabled::sub-page:horizontal { background: #2c3347; }

#VolumeSlider::handle:horizontal {
    width: 12px; height: 12px;
    margin: -3px 0;
    border-radius: 6px;
}

/* ---------- Видео ---------- */
#VideoSurface, #IdlePage, #AudioPage { background-color: #000000; }
#IdleLogo { color: #3a4157; }
#IdleHint { color: #5b6478; font-size: 11pt; }
#IdleSubHint { color: #3f4759; font-size: 9.5pt; }
#AudioTitle { color: #ffffff; font-size: 14pt; font-weight: 600; }
#AudioSub { color: #9aa3b5; font-size: 10pt; }

/* ---------- Плейлист ---------- */
#PlaylistPanel {
    background-color: #12151d;
    border-left: 1px solid #1e2330;
}
#PlaylistHeader { font-size: 11pt; font-weight: 600; color: #ffffff; }
#PlaylistCount { color: #5b6478; font-size: 9pt; }

QListWidget {
    background-color: #12151d;
    border: none;
    padding: 4px;
}
QListWidget::item {
    padding: 7px 8px;
    border-radius: 6px;
    color: #c6cdda;
}
QListWidget::item:hover { background-color: #1c2130; }
QListWidget::item:selected {
    background-color: #262b3d;
    color: #ffffff;
}

/* ---------- Меню ---------- */
QMenu {
    background-color: #161a23;
    border: 1px solid #2c3347;
    border-radius: 8px;
    padding: 6px;
}
QMenu::item {
    padding: 6px 24px 6px 12px;
    border-radius: 6px;
    color: #dfe3ea;
}
QMenu::item:selected { background-color: #262b3d; }
QMenu::item:checked { color: #8b7bff; font-weight: 600; }
QMenu::separator { height: 1px; background: #2c3347; margin: 5px 8px; }

/* ---------- Скроллбары ---------- */
QScrollBar:vertical {
    background: transparent; width: 8px; margin: 2px;
}
QScrollBar::handle:vertical {
    background: #2c3347; border-radius: 4px; min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #3a4157; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

/* ---------- Статусбар и диалоги ---------- */
QStatusBar {
    background-color: #0f1117;
    color: #5b6478;
    font-size: 9pt;
}
QStatusBar::item { border: none; }

QDialog, QMessageBox, QInputDialog { background-color: #161a23; }
QLineEdit {
    background-color: #0f1117;
    border: 1px solid #2c3347;
    border-radius: 6px;
    padding: 6px 8px;
    color: #dfe3ea;
    selection-background-color: #7c5cff;
}
QLineEdit:focus { border-color: #7c5cff; }
QPushButton {
    background-color: #262b3d;
    border: none;
    border-radius: 6px;
    padding: 6px 18px;
    color: #dfe3ea;
}
QPushButton:hover { background-color: #2c3347; }
QPushButton:pressed { background-color: #1c2130; }
QLabel { background: transparent; }
"""
