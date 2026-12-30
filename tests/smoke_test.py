"""Дымовой тест: интерфейс создаётся без ошибок, движок реально играет звук.

Запуск:  python tests/smoke_test.py
"""
import math
import os
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# тест не должен трогать реальные настройки пользователя
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="droid_test_")

import vlc  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from droid.engine import Engine  # noqa: E402
from droid.main_window import MainWindow  # noqa: E402
from droid.style import STYLESHEET  # noqa: E402


def make_test_wav(path: Path, seconds: float = 2.0, rate: int = 44100) -> None:
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(int(rate * seconds)):
            value = int(12000 * math.sin(2 * math.pi * 440 * i / rate))
            frames += struct.pack("<h", value)
        w.writeframes(bytes(frames))


def main() -> int:
    app = QApplication([])
    app.setStyleSheet(STYLESHEET)

    print("1. Создание главного окна...")
    window = MainWindow()
    window.show()
    for _ in range(10):
        app.processEvents()
        time.sleep(0.05)
    print("   OK: окно создано, таймер работает")

    print("2. Проверка движка libvlc на реальном WAV-файле...")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "tone.wav"
        make_test_wav(wav)
        engine = Engine()
        engine.open(str(wav))
        engine.set_volume(0)
        engine.play()
        deadline = time.time() + 10
        while time.time() < deadline:
            if engine.state() == vlc.State.Playing and engine.time_ms() > 100:
                break
            time.sleep(0.1)
        state = engine.state()
        pos = engine.time_ms()
        length = engine.length_ms()
        assert state == vlc.State.Playing, f"ожидалось Playing, получено {state}"
        assert pos > 100, f"позиция не движется: {pos}"
        assert length > 1500, f"неверная длительность: {length}"
        engine.toggle_pause()
        time.sleep(0.3)
        assert engine.state() == vlc.State.Paused, "пауза не сработала"
        engine.stop()
        engine.release()
        print(f"   OK: воспроизведение (pos={pos} мс, len={length} мс), пауза, стоп")

    print("3. Плейлист и элементы управления...")
    added = window.playlist.add_paths(["C:/music/a.mp3", "C:/music/b.mkv", "C:/music/a.mp3"])
    assert len(added) == 2, "дубликаты должны отбрасываться"
    assert window.playlist.list.count() == 2
    window.playlist.set_current("C:/music/b.mkv")
    window.playlist.remove_selected()
    window._cycle_repeat()
    window._toggle_shuffle(True)
    window.set_rate(1.5)
    for _ in range(5):
        app.processEvents()
    print("   OK: плейлист, повтор, перемешивание, скорость")

    window.close()
    print("\nВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
