from __future__ import annotations

import random
from datetime import datetime
from pathlib import Path

import vlc
from PySide6.QtCore import QByteArray, QSize, Qt, QTimer, QEvent
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, icons
from .engine import Engine
from .playlist import PlaylistPanel
from .settings import load_settings, save_settings
from .utils import MEDIA_EXTS, format_time, is_media_file, is_url, scan_folder
from .widgets import SeekSlider

RATES = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
ASPECTS = [("По умолчанию", None), ("16:9", "16:9"), ("4:3", "4:3"), ("18:9", "18:9"), ("2.35:1", "235:100")]

REPEAT_OFF, REPEAT_ALL, REPEAT_ONE = 0, 1, 2


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icons.app_icon())
        self.setMinimumSize(900, 560)
        self.resize(1150, 700)
        self.setAcceptDrops(True)

        self.engine = Engine()
        self._current: str | None = None
        self._rate = 1.0
        self._repeat = REPEAT_OFF
        self._shuffle = False
        self._resume: tuple[str, int] | None = None
        self._resume_selected: str | None = None
        self._closing = False
        self._last_state = vlc.State.NothingSpecial
        self._playlist_was_visible = True

        self._build_ui()
        self._build_menus()
        self._build_shortcuts()
        self._restore_settings()

        self.engine.attach_video(int(self.video_page.winId()))

        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self._fs_hide_timer = QTimer(self)
        self._fs_hide_timer.setSingleShot(True)
        self._fs_hide_timer.setInterval(2500)
        self._fs_hide_timer.timeout.connect(self._hide_fs_controls)

    # ========================================================= UI

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        # --- верхняя панель ---
        self.topbar = QWidget()
        self.topbar.setObjectName("TopBar")
        top = QHBoxLayout(self.topbar)
        top.setContentsMargins(14, 8, 14, 8)
        top.setSpacing(8)

        logo = QLabel()
        logo.setPixmap(icons.app_icon().pixmap(26, 26))
        title = QLabel(APP_NAME)
        title.setObjectName("AppTitle")
        self.media_title = QLabel("Медиафайл не открыт")
        self.media_title.setObjectName("MediaTitle")
        self.media_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        top.addWidget(logo)
        top.addWidget(title)
        top.addSpacing(18)
        top.addWidget(self.media_title, 1)

        self.btn_open = self._top_button("file", "Открыть файлы (Ctrl+O)")
        self.btn_open.clicked.connect(self.open_files)
        self.btn_folder = self._top_button("folder", "Открыть папку (Ctrl+D)")
        self.btn_folder.clicked.connect(self.open_folder)
        self.btn_url = self._top_button("link", "Открыть сетевой поток (Ctrl+U)")
        self.btn_url.clicked.connect(self.open_url)
        self.btn_menu = self._top_button("sliders", "Настройки воспроизведения")
        self.btn_menu.setPopupMode(QToolButton.InstantPopup)
        self.btn_playlist = self._top_button("playlist", "Плейлист (Ctrl+L)")
        self.btn_playlist.setCheckable(True)
        self.btn_playlist.setChecked(True)
        self.btn_playlist.toggled.connect(self._toggle_playlist)

        for b in (self.btn_open, self.btn_folder, self.btn_url, self.btn_menu, self.btn_playlist):
            top.addWidget(b)
        root.addWidget(self.topbar)

        # --- центральная область ---
        middle = QHBoxLayout()
        middle.setContentsMargins(0, 0, 0, 0)
        middle.setSpacing(0)

        self.stack = QStackedWidget()
        self.idle_page = self._make_idle_page()
        self.video_page = QWidget()
        self.video_page.setObjectName("VideoSurface")
        self.video_page.setAttribute(Qt.WA_NativeWindow)
        self.audio_page = self._make_audio_page()
        self.stack.addWidget(self.idle_page)
        self.stack.addWidget(self.video_page)
        self.stack.addWidget(self.audio_page)
        middle.addWidget(self.stack, 1)

        self.playlist = PlaylistPanel()
        self.playlist.play_requested.connect(self.play_path)
        self.playlist.add_files_requested.connect(self.open_files)
        self.playlist.add_folder_requested.connect(self.open_folder)
        middle.addWidget(self.playlist)
        root.addLayout(middle, 1)

        for page in (self.idle_page, self.video_page, self.audio_page):
            page.installEventFilter(self)
            page.setMouseTracking(True)
            for child in page.findChildren(QWidget):
                child.installEventFilter(self)

        # --- нижняя панель управления ---
        self.controls = QWidget()
        self.controls.setObjectName("Controls")
        self.controls.installEventFilter(self)
        self.controls.setMouseTracking(True)
        ctrl = QVBoxLayout(self.controls)
        ctrl.setContentsMargins(16, 10, 16, 12)
        ctrl.setSpacing(8)

        seek_row = QHBoxLayout()
        seek_row.setSpacing(10)
        self.elapsed = QLabel("0:00")
        self.elapsed.setObjectName("TimeLabel")
        self.elapsed.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.total = QLabel("0:00")
        self.total.setObjectName("TimeLabel")
        self.seek = SeekSlider()
        self.seek.sliderReleased.connect(lambda: self.engine.set_time_ms(self.seek.value()))
        seek_row.addWidget(self.elapsed)
        seek_row.addWidget(self.seek, 1)
        seek_row.addWidget(self.total)
        ctrl.addLayout(seek_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        self.btn_shuffle = self._ctrl_button("shuffle", "Перемешать")
        self.btn_shuffle.setCheckable(True)
        self.btn_shuffle.toggled.connect(self._toggle_shuffle)
        self.btn_repeat = self._ctrl_button("repeat", "Повтор: выключен")
        self.btn_repeat.clicked.connect(self._cycle_repeat)

        self.btn_prev = self._ctrl_button("prev", "Предыдущий (P)")
        self.btn_prev.clicked.connect(self.prev_track)
        self.btn_play = QPushButton()
        self.btn_play.setObjectName("PlayButton")
        self.btn_play.setIcon(icons.icon("play", "#ffffff", 44))
        self.btn_play.setIconSize(QSize(22, 22))
        self.btn_play.setCursor(Qt.PointingHandCursor)
        self.btn_play.setFocusPolicy(Qt.NoFocus)
        self.btn_play.setToolTip("Воспроизвести / пауза (Пробел)")
        self.btn_play.clicked.connect(self.toggle_play)
        self.btn_stop = self._ctrl_button("stop", "Стоп (S)")
        self.btn_stop.clicked.connect(self.stop)
        self.btn_next = self._ctrl_button("next", "Следующий (N)")
        self.btn_next.clicked.connect(self.next_track)

        self.btn_mute = self._ctrl_button("volume", "Звук (M)")
        self.btn_mute.clicked.connect(self.toggle_mute)
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setObjectName("VolumeSlider")
        self.volume.setRange(0, 125)
        self.volume.setValue(80)
        self.volume.setFixedWidth(110)
        self.volume.setFocusPolicy(Qt.NoFocus)
        self.volume.setToolTip("Громкость (↑/↓)")
        self.volume.valueChanged.connect(self._volume_changed)

        self.btn_speed = QToolButton()
        self.btn_speed.setObjectName("SpeedButton")
        self.btn_speed.setText("1×")
        self.btn_speed.setToolTip("Скорость воспроизведения ( [ и ] )")
        self.btn_speed.setCursor(Qt.PointingHandCursor)
        self.btn_speed.setFocusPolicy(Qt.NoFocus)
        self.btn_speed.setPopupMode(QToolButton.InstantPopup)

        self.btn_snapshot = self._ctrl_button("camera", "Снимок кадра")
        self.btn_snapshot.clicked.connect(self.take_snapshot)
        self.btn_fullscreen = self._ctrl_button("fullscreen", "Полный экран (F)")
        self.btn_fullscreen.clicked.connect(self.toggle_fullscreen)

        btn_row.addWidget(self.btn_shuffle)
        btn_row.addWidget(self.btn_repeat)
        btn_row.addSpacing(14)
        btn_row.addWidget(self.btn_prev)
        btn_row.addWidget(self.btn_play)
        btn_row.addWidget(self.btn_stop)
        btn_row.addWidget(self.btn_next)
        btn_row.addSpacing(14)
        btn_row.addWidget(self.btn_mute)
        btn_row.addWidget(self.volume)
        btn_row.addStretch(1)
        btn_row.addWidget(self.btn_speed)
        btn_row.addWidget(self.btn_snapshot)
        btn_row.addWidget(self.btn_fullscreen)
        ctrl.addLayout(btn_row)
        root.addWidget(self.controls)

        self.statusBar().showMessage("Готов к работе — откройте файл или перетащите его в окно")

    def _top_button(self, icon_name: str, tooltip: str) -> QToolButton:
        btn = QToolButton()
        btn.setIcon(icons.icon(icon_name))
        btn.setIconSize(QSize(20, 20))
        btn.setToolTip(tooltip)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFocusPolicy(Qt.NoFocus)
        return btn

    def _ctrl_button(self, icon_name: str, tooltip: str) -> QToolButton:
        btn = self._top_button(icon_name, tooltip)
        btn.setIconSize(QSize(20, 20))
        return btn

    def _make_idle_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("IdlePage")
        lay = QVBoxLayout(page)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(14)
        logo = QLabel()
        logo.setObjectName("IdleLogo")
        logo.setPixmap(icons.app_icon().pixmap(96, 96))
        logo.setAlignment(Qt.AlignCenter)
        hint = QLabel("Перетащите медиафайлы сюда")
        hint.setObjectName("IdleHint")
        hint.setAlignment(Qt.AlignCenter)
        sub = QLabel("Ctrl+O — открыть файлы · Ctrl+D — папку · Ctrl+U — сетевой поток")
        sub.setObjectName("IdleSubHint")
        sub.setAlignment(Qt.AlignCenter)
        lay.addWidget(logo)
        lay.addWidget(hint)
        lay.addWidget(sub)
        return page

    def _make_audio_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("AudioPage")
        lay = QVBoxLayout(page)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(14)
        note = QLabel()
        note.setPixmap(icons.pixmap("music", icons.ACCENT, 128))
        note.setAlignment(Qt.AlignCenter)
        self.audio_title = QLabel("")
        self.audio_title.setObjectName("AudioTitle")
        self.audio_title.setAlignment(Qt.AlignCenter)
        self.audio_title.setWordWrap(True)
        sub = QLabel("Аудио · " + APP_NAME)
        sub.setObjectName("AudioSub")
        sub.setAlignment(Qt.AlignCenter)
        lay.addWidget(note)
        lay.addWidget(self.audio_title)
        lay.addWidget(sub)
        return page

    # ========================================================= меню

    def _build_menus(self) -> None:
        # скорость
        speed_menu = QMenu(self)
        group = QActionGroup(self)
        group.setExclusive(True)
        for rate in RATES:
            act = QAction(f"{rate:g}×", self, checkable=True)
            act.setChecked(rate == 1.0)
            act.triggered.connect(lambda _=False, r=rate: self.set_rate(r))
            group.addAction(act)
            speed_menu.addAction(act)
        self.btn_speed.setMenu(speed_menu)

        # основное меню настроек (динамические части обновляются при открытии)
        self.menu = QMenu(self)
        self.menu.aboutToShow.connect(self._refresh_menu)
        self.btn_menu.setMenu(self.menu)

    def _refresh_menu(self) -> None:
        self.menu.clear()

        audio_menu = self.menu.addMenu(icons.icon("volume"), "Аудиодорожка")
        tracks = self.engine.audio_tracks()
        if len(tracks) > 1:
            group = QActionGroup(self.menu)
            current = self.engine.audio_track_id()
            for tid, name in tracks:
                act = QAction(name, self.menu, checkable=True)
                act.setChecked(tid == current)
                act.triggered.connect(lambda _=False, t=tid: self.engine.set_audio_track(t))
                group.addAction(act)
                audio_menu.addAction(act)
        else:
            audio_menu.addAction("(нет доступных дорожек)").setEnabled(False)

        sub_menu = self.menu.addMenu(icons.icon("file"), "Субтитры")
        subs = self.engine.subtitle_tracks()
        if subs:
            group = QActionGroup(self.menu)
            current = self.engine.subtitle_track_id()
            for tid, name in subs:
                act = QAction(name, self.menu, checkable=True)
                act.setChecked(tid == current)
                act.triggered.connect(lambda _=False, t=tid: self.engine.set_subtitle_track(t))
                group.addAction(act)
                sub_menu.addAction(act)
        sub_menu.addAction(icons.icon("plus"), "Добавить файл субтитров…", self.add_subtitle_file)

        aspect_menu = self.menu.addMenu(icons.icon("fullscreen"), "Соотношение сторон")
        group = QActionGroup(self.menu)
        for label, value in ASPECTS:
            act = QAction(label, self.menu, checkable=True)
            act.setChecked(value == getattr(self, "_aspect", None))
            act.triggered.connect(lambda _=False, v=value: self._set_aspect(v))
            group.addAction(act)
            aspect_menu.addAction(act)

        self.menu.addSeparator()
        self.menu.addAction(icons.icon("camera"), "Снимок кадра", self.take_snapshot)
        self.menu.addAction(icons.icon("info"), "Информация о медиа", self.media_info)
        self.menu.addAction(icons.icon("keyboard"), "Горячие клавиши", self.show_hotkeys)

    def _set_aspect(self, value: str | None) -> None:
        self._aspect = value
        self.engine.set_aspect_ratio(value)

    def _build_shortcuts(self) -> None:
        def sc(key, slot):
            QShortcut(QKeySequence(key), self, slot)

        sc(Qt.Key_Space, self.toggle_play)
        sc(Qt.Key_F, self.toggle_fullscreen)
        sc(Qt.Key_M, self.toggle_mute)
        sc(Qt.Key_S, self.stop)
        sc(Qt.Key_N, self.next_track)
        sc(Qt.Key_P, self.prev_track)
        sc(Qt.Key_Escape, self._exit_fullscreen)
        sc(Qt.Key_Left, lambda: self.engine.seek_by(-5000))
        sc(Qt.Key_Right, lambda: self.engine.seek_by(5000))
        sc("Ctrl+Left", lambda: self.engine.seek_by(-30000))
        sc("Ctrl+Right", lambda: self.engine.seek_by(30000))
        sc(Qt.Key_Up, lambda: self.volume.setValue(self.volume.value() + 5))
        sc(Qt.Key_Down, lambda: self.volume.setValue(self.volume.value() - 5))
        sc("Ctrl+O", self.open_files)
        sc("Ctrl+D", self.open_folder)
        sc("Ctrl+U", self.open_url)
        sc("Ctrl+L", lambda: self.btn_playlist.toggle())
        sc(Qt.Key_BracketLeft, lambda: self._step_rate(-1))
        sc(Qt.Key_BracketRight, lambda: self._step_rate(1))

    # ========================================================= открытие файлов

    def open_files(self) -> None:
        patterns = " ".join(f"*{e}" for e in sorted(MEDIA_EXTS))
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Открыть медиафайлы", "", f"Медиафайлы ({patterns});;Все файлы (*)"
        )
        if paths:
            self.add_and_maybe_play(paths)

    def open_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Открыть папку с медиа")
        if folder:
            files = [str(p) for p in scan_folder(Path(folder))]
            if not files:
                self.statusBar().showMessage("В папке не найдено медиафайлов", 5000)
                return
            self.add_and_maybe_play(files)

    def open_url(self) -> None:
        url, ok = QInputDialog.getText(
            self, "Сетевой поток", "URL (http, https, rtsp, rtmp…):"
        )
        if ok and url.strip():
            url = url.strip()
            self.playlist.add_paths([url])
            self.play_path(url)

    def add_and_maybe_play(self, paths: list[str]) -> None:
        added = self.playlist.add_paths(paths)
        if added:
            self.statusBar().showMessage(f"Добавлено в плейлист: {len(added)}", 4000)
            if self._current is None:
                self.play_path(added[0])

    def add_subtitle_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Открыть субтитры", "", "Субтитры (*.srt *.ass *.ssa *.sub *.vtt);;Все файлы (*)"
        )
        if path:
            if self.engine.add_subtitle_file(path):
                self.statusBar().showMessage(f"Субтитры добавлены: {Path(path).name}", 4000)
            else:
                self.statusBar().showMessage("Не удалось добавить субтитры (нет видео?)", 5000)

    # ========================================================= воспроизведение

    def play_path(self, path: str) -> None:
        self._current = path
        self.engine.open(path)
        self.engine.play()
        self.playlist.set_current(path)
        self.stack.setCurrentWidget(self.video_page)

        name = path if is_url(path) else Path(path).stem
        self.media_title.setText(name)
        self.media_title.setToolTip(path)
        self.audio_title.setText(name)
        self.setWindowTitle(f"{name} — {APP_NAME}")

        if self._rate != 1.0:
            QTimer.singleShot(600, lambda: self._apply_rate(path))
        if self._resume and self._resume[0] == path and self._resume[1] > 5000:
            _, ms = self._resume
            self._resume = None
            QTimer.singleShot(800, lambda: self._apply_resume(path, ms))

    def _apply_rate(self, path: str) -> None:
        if self._current == path:
            self.engine.set_rate(self._rate)

    def _apply_resume(self, path: str, ms: int) -> None:
        if self._current == path and self.engine.length_ms() > ms:
            self.engine.set_time_ms(ms)
            self.statusBar().showMessage(f"Продолжение с {format_time(ms)}", 4000)

    def toggle_play(self) -> None:
        st = self.engine.state()
        if st in (vlc.State.Playing, vlc.State.Paused):
            self.engine.toggle_pause()
        elif self._current is not None:
            self.play_path(self._current)
        elif self.playlist.paths():
            item = self.playlist.list.currentItem()
            path = item.data(Qt.UserRole) if item else self.playlist.paths()[0]
            self.play_path(path)
        else:
            self.open_files()

    def stop(self) -> None:
        self.engine.stop()
        self.seek.setValue(0)
        self.elapsed.setText("0:00")
        self.statusBar().showMessage("Остановлено", 3000)

    def _track_step(self, step: int, auto: bool = False) -> None:
        paths = self.playlist.paths()
        if not paths:
            return
        if self._shuffle and len(paths) > 1:
            others = [p for p in paths if p != self._current]
            self.play_path(random.choice(others))
            return
        idx = self.playlist.index_of(self._current)
        nxt = idx + step
        if nxt >= len(paths):
            if auto and self._repeat == REPEAT_OFF:
                self.stop()
                return
            nxt = 0
        if nxt < 0:
            nxt = len(paths) - 1
        self.play_path(paths[nxt])

    def next_track(self) -> None:
        self._track_step(1)

    def prev_track(self) -> None:
        if self.engine.time_ms() > 3000:
            self.engine.set_time_ms(0)
        else:
            self._track_step(-1)

    def _on_ended(self) -> None:
        if self._repeat == REPEAT_ONE and self._current:
            self.engine.set_time_ms(0)
            self.engine.play()
            return
        self._track_step(1, auto=True)

    # ========================================================= параметры

    def set_rate(self, rate: float) -> None:
        self._rate = rate
        self.engine.set_rate(rate)
        self.btn_speed.setText(f"{rate:g}×")

    def _step_rate(self, direction: int) -> None:
        idx = RATES.index(self._rate) if self._rate in RATES else RATES.index(1.0)
        idx = max(0, min(len(RATES) - 1, idx + direction))
        self.set_rate(RATES[idx])

    def _volume_changed(self, value: int) -> None:
        self.engine.set_volume(value)
        self._update_volume_icon()

    def toggle_mute(self) -> None:
        self.engine.toggle_mute()
        self._update_volume_icon()

    def _update_volume_icon(self) -> None:
        muted = self.engine.is_muted() or self.volume.value() == 0
        self.btn_mute.setIcon(icons.icon("mute" if muted else "volume"))
        self.btn_mute.setToolTip("Включить звук (M)" if muted else "Выключить звук (M)")

    def _toggle_shuffle(self, on: bool) -> None:
        self._shuffle = on
        self.btn_shuffle.setIcon(icons.icon("shuffle", icons.ACCENT if on else icons.FG))
        self.btn_shuffle.setToolTip(f"Перемешать: {'вкл' if on else 'выкл'}")

    def _cycle_repeat(self) -> None:
        self._repeat = (self._repeat + 1) % 3
        if self._repeat == REPEAT_OFF:
            self.btn_repeat.setIcon(icons.icon("repeat"))
            self.btn_repeat.setToolTip("Повтор: выключен")
        elif self._repeat == REPEAT_ALL:
            self.btn_repeat.setIcon(icons.icon("repeat", icons.ACCENT))
            self.btn_repeat.setToolTip("Повтор: весь плейлист")
        else:
            self.btn_repeat.setIcon(icons.icon("repeatone", icons.ACCENT))
            self.btn_repeat.setToolTip("Повтор: один файл")

    def _toggle_playlist(self, visible: bool) -> None:
        self.playlist.setVisible(visible)

    # ========================================================= прочее

    def take_snapshot(self) -> None:
        if not self.engine.has_video():
            self.statusBar().showMessage("Снимок доступен только при воспроизведении видео", 4000)
            return
        folder = Path.home() / "Pictures" / "DroidMediaPlayer"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"snapshot_{datetime.now():%Y%m%d_%H%M%S}.png"
        if self.engine.take_snapshot(str(path)):
            self.statusBar().showMessage(f"Снимок сохранён: {path}", 6000)
        else:
            self.statusBar().showMessage("Не удалось сохранить снимок", 4000)

    def media_info(self) -> None:
        if self._current is None:
            QMessageBox.information(self, "Информация о медиа", "Медиафайл не открыт.")
            return
        lines = [f"<b>Источник:</b> {self._current}"]
        if not is_url(self._current):
            p = Path(self._current)
            if p.exists():
                size_mb = p.stat().st_size / (1024 * 1024)
                lines.append(f"<b>Размер:</b> {size_mb:.1f} МБ")
        length = self.engine.length_ms()
        if length > 0:
            lines.append(f"<b>Длительность:</b> {format_time(length)}")
        w, h = self.engine.video_size()
        if w and h:
            lines.append(f"<b>Разрешение видео:</b> {w}×{h}")
        QMessageBox.information(self, "Информация о медиа", "<br>".join(lines))

    def show_hotkeys(self) -> None:
        QMessageBox.information(
            self,
            "Горячие клавиши",
            "<table cellspacing='6'>"
            "<tr><td><b>Пробел</b></td><td>Пауза / воспроизведение</td></tr>"
            "<tr><td><b>← / →</b></td><td>Перемотка ±5 секунд</td></tr>"
            "<tr><td><b>Ctrl+← / →</b></td><td>Перемотка ±30 секунд</td></tr>"
            "<tr><td><b>↑ / ↓</b></td><td>Громкость</td></tr>"
            "<tr><td><b>M</b></td><td>Выключить звук</td></tr>"
            "<tr><td><b>F / двойной клик</b></td><td>Полный экран</td></tr>"
            "<tr><td><b>Esc</b></td><td>Выйти из полного экрана</td></tr>"
            "<tr><td><b>N / P</b></td><td>Следующий / предыдущий трек</td></tr>"
            "<tr><td><b>S</b></td><td>Стоп</td></tr>"
            "<tr><td><b>[ / ]</b></td><td>Скорость воспроизведения</td></tr>"
            "<tr><td><b>Ctrl+O / Ctrl+D / Ctrl+U</b></td><td>Файлы / папка / URL</td></tr>"
            "<tr><td><b>Ctrl+L</b></td><td>Показать / скрыть плейлист</td></tr>"
            "</table>",
        )

    # ========================================================= полный экран

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self._exit_fullscreen()
        else:
            self._playlist_was_visible = self.playlist.isVisible()
            self.topbar.hide()
            self.statusBar().hide()
            self.playlist.hide()
            self.showFullScreen()
            self.btn_fullscreen.setIcon(icons.icon("exitfullscreen"))
            self._fs_hide_timer.start()

    def _exit_fullscreen(self) -> None:
        if not self.isFullScreen():
            return
        self._fs_hide_timer.stop()
        self.showNormal()
        self.topbar.show()
        self.statusBar().show()
        self.playlist.setVisible(self._playlist_was_visible)
        self.controls.show()
        self.unsetCursor()
        self.btn_fullscreen.setIcon(icons.icon("fullscreen"))

    def _show_fs_controls(self) -> None:
        self.controls.show()
        self.unsetCursor()
        self._fs_hide_timer.start()

    def _hide_fs_controls(self) -> None:
        if self.isFullScreen():
            self.controls.hide()
            self.setCursor(Qt.BlankCursor)

    def eventFilter(self, obj, ev):
        if not hasattr(self, "controls") or self._closing:
            return super().eventFilter(obj, ev)
        try:
            pages = (self.idle_page, self.video_page, self.audio_page)
            if obj in pages or obj.parent() in pages:
                if ev.type() == QEvent.MouseButtonDblClick and ev.button() == Qt.LeftButton:
                    self.toggle_fullscreen()
                    return True
            if obj in (*pages, self.controls):
                if ev.type() == QEvent.MouseMove and self.isFullScreen():
                    self._show_fs_controls()
        except RuntimeError:
            return False
        return super().eventFilter(obj, ev)

    # ========================================================= drag & drop

    def dragEnterEvent(self, ev) -> None:
        if ev.mimeData().hasUrls():
            ev.acceptProposedAction()

    def dropEvent(self, ev) -> None:
        paths: list[str] = []
        for url in ev.mimeData().urls():
            if url.isLocalFile():
                p = Path(url.toLocalFile())
                if p.is_dir():
                    paths.extend(str(f) for f in scan_folder(p))
                elif is_media_file(p):
                    paths.append(str(p))
            elif url.scheme() in ("http", "https", "rtsp", "rtmp"):
                paths.append(url.toString())
        if paths:
            self.add_and_maybe_play(paths)
            ev.acceptProposedAction()

    # ========================================================= таймер

    def _tick(self) -> None:
        st = self.engine.state()

        if st == vlc.State.Ended and self._last_state != vlc.State.Ended:
            self._on_ended()
            st = self.engine.state()
        elif st == vlc.State.Error and self._last_state != vlc.State.Error:
            self.statusBar().showMessage(
                f"Не удалось воспроизвести: {self._current}", 6000
            )
        self._last_state = st

        playing = st in (vlc.State.Playing, vlc.State.Buffering, vlc.State.Opening)
        self.btn_play.setIcon(icons.icon("pause" if playing else "play", "#ffffff", 44))

        length = self.engine.length_ms()
        time = self.engine.time_ms()
        if length > 0:
            if self.seek.maximum() != length:
                self.seek.setRange(0, length)
            self.seek.setEnabled(True)
            if not self.seek.dragging:
                self.seek.setValue(max(0, time))
            self.total.setText(format_time(length))
        else:
            self.seek.setEnabled(False)
        self.elapsed.setText(format_time(max(0, time)))

        if self._current and st not in (vlc.State.NothingSpecial, vlc.State.Stopped):
            if self.engine.has_video():
                if self.stack.currentWidget() is not self.video_page:
                    self.stack.setCurrentWidget(self.video_page)
            elif st in (vlc.State.Playing, vlc.State.Paused):
                if self.stack.currentWidget() is not self.audio_page:
                    self.stack.setCurrentWidget(self.audio_page)
        elif self.stack.currentWidget() is not self.idle_page:
            self.stack.setCurrentWidget(self.idle_page)

    # ========================================================= настройки

    def _restore_settings(self) -> None:
        data = load_settings()
        geo = data.get("geometry")
        if geo:
            try:
                self.restoreGeometry(QByteArray.fromHex(geo.encode()))
            except (ValueError, TypeError):
                pass
        self.volume.setValue(int(data.get("volume", 80)))
        if data.get("muted"):
            self.engine.toggle_mute()
        self._update_volume_icon()
        rate = float(data.get("rate", 1.0))
        if rate in RATES:
            self.set_rate(rate)
        self._repeat = int(data.get("repeat", REPEAT_OFF)) % 3
        if self._repeat == REPEAT_ALL:
            self.btn_repeat.setIcon(icons.icon("repeat", icons.ACCENT))
            self.btn_repeat.setToolTip("Повтор: весь плейлист")
        elif self._repeat == REPEAT_ONE:
            self.btn_repeat.setIcon(icons.icon("repeatone", icons.ACCENT))
            self.btn_repeat.setToolTip("Повтор: один файл")
        if data.get("shuffle"):
            self.btn_shuffle.setChecked(True)
        visible = bool(data.get("playlist_visible", True))
        self.btn_playlist.setChecked(visible)
        self.playlist.setVisible(visible)

        paths = [p for p in data.get("playlist", []) if is_url(p) or Path(p).exists()]
        self.playlist.add_paths(paths)
        current = data.get("current")
        if current in paths:
            self.playlist.set_current(current)
            self._resume_selected = current
            position = int(data.get("position", 0))
            if position > 5000:
                self._resume = (current, position)
                self._resume_selected = current

    def _save_settings(self) -> None:
        current = self._current or self._resume_selected
        position = self.engine.time_ms() if self._current else 0
        if self._resume and current == self._resume[0] and not self._current:
            position = self._resume[1]
        save_settings(
            {
                "geometry": bytes(self.saveGeometry().toHex()).decode(),
                "volume": self.volume.value(),
                "muted": self.engine.is_muted(),
                "rate": self._rate,
                "repeat": self._repeat,
                "shuffle": self._shuffle,
                "playlist_visible": self.playlist.isVisible() or (
                    self.isFullScreen() and self._playlist_was_visible
                ),
                "playlist": self.playlist.paths(),
                "current": current,
                "position": max(0, position),
            }
        )

    def closeEvent(self, ev) -> None:
        self._closing = True
        self._timer.stop()
        self._save_settings()
        self.engine.release()
        ev.accept()

    def open_paths(self, paths: list[str]) -> None:
        """Файлы, переданные через командную строку."""
        expanded: list[str] = []
        for raw in paths:
            p = Path(raw)
            if p.is_dir():
                expanded.extend(str(f) for f in scan_folder(p))
            elif is_media_file(p) or is_url(raw):
                expanded.append(raw)
        if expanded:
            self.add_and_maybe_play(expanded)
