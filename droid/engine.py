from __future__ import annotations

import vlc


class Engine:
    """Обёртка над libvlc: воспроизведение любых форматов через движок VLC."""

    def __init__(self) -> None:
        self.instance = vlc.Instance("--no-video-title-show", "--quiet")
        if self.instance is None:
            raise RuntimeError(
                "Не найден движок libvlc. Установите VLC media player "
                "с https://www.videolan.org/vlc/"
            )
        self.player = self.instance.media_player_new()
        self._media: vlc.Media | None = None
        self._released = False

    def attach_video(self, hwnd: int) -> None:
        self.player.set_hwnd(hwnd)

    def open(self, location: str) -> None:
        media = self.instance.media_new(location)
        self.player.set_media(media)
        if self._media is not None:
            self._media.release()
        self._media = media

    def play(self) -> None:
        self.player.play()

    def toggle_pause(self) -> None:
        self.player.pause()

    def stop(self) -> None:
        self.player.stop()

    def state(self) -> vlc.State:
        return self.player.get_state()

    def time_ms(self) -> int:
        if self._released:
            return 0
        return self.player.get_time()

    def length_ms(self) -> int:
        return self.player.get_length()

    def set_time_ms(self, ms: int) -> None:
        self.player.set_time(max(0, int(ms)))

    def seek_by(self, delta_ms: int) -> None:
        length = self.length_ms()
        target = self.time_ms() + delta_ms
        if length > 0:
            target = min(target, length - 500)
        self.set_time_ms(max(0, target))

    def volume(self) -> int:
        return self.player.audio_get_volume()

    def set_volume(self, value: int) -> None:
        self.player.audio_set_volume(max(0, min(125, int(value))))

    def is_muted(self) -> bool:
        if self._released:
            return False
        return bool(self.player.audio_get_mute())

    def toggle_mute(self) -> None:
        self.player.audio_toggle_mute()

    def set_rate(self, rate: float) -> None:
        self.player.set_rate(float(rate))

    def has_video(self) -> bool:
        return bool(self.player.has_vout())

    def video_size(self) -> tuple[int, int]:
        return self.player.video_get_size(0)

    def audio_tracks(self) -> list[tuple[int, str]]:
        raw = self.player.audio_get_track_description() or []
        return [(i, name.decode("utf-8", "replace")) for i, name in raw]

    def set_audio_track(self, track_id: int) -> None:
        self.player.audio_set_track(track_id)

    def audio_track_id(self) -> int:
        return self.player.audio_get_track()

    def subtitle_tracks(self) -> list[tuple[int, str]]:
        raw = self.player.video_get_spu_description() or []
        return [(i, name.decode("utf-8", "replace")) for i, name in raw]

    def set_subtitle_track(self, track_id: int) -> None:
        self.player.video_set_spu(track_id)

    def subtitle_track_id(self) -> int:
        return self.player.video_get_spu()

    def add_subtitle_file(self, path: str) -> bool:
        return self.player.video_set_subtitle_file(path) == 0

    def set_aspect_ratio(self, ratio: str | None) -> None:
        self.player.video_set_aspect_ratio(ratio.encode() if ratio else None)

    def take_snapshot(self, path: str) -> bool:
        return self.player.video_take_snapshot(0, path, 0, 0) == 0

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        self.player.stop()
        if self._media is not None:
            self._media.release()
            self._media = None
        self.player.release()
        self.instance.release()
