from pathlib import Path
import pygame


class AudioManager:
    _EXTENSIONS = (".mp3", ".ogg", ".wav")
    _VOLUME_STEPS = (0.0, 0.30, 0.60, 1.0)

    def __init__(self, base_dir="assets/audio"):
        self.base_dir = Path(base_dir)
        self.available = False
        self.muted = False
        self._vol_idx = 2
        self._current_track = None
        self._last_state = None
        self._fallback_track = None
        self._fallback_resolved = False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.available = True
        except pygame.error:
            self.available = False

    @property
    def volume(self):
        return 0.0 if self.muted else self._VOLUME_STEPS[self._vol_idx]

    def _get_fallback_track(self):
        if self._fallback_resolved:
            return self._fallback_track
        self._fallback_resolved = True
        if not self.base_dir.exists():
            return None
        for ext in self._EXTENSIONS:
            matches = sorted(self.base_dir.glob(f"*{ext}"))
            if matches:
                self._fallback_track = matches[0]
                return self._fallback_track
        return None

    def _resolve_track(self, preferred_stems):
        if not self.base_dir.exists():
            return None

        for stem in preferred_stems:
            for ext in self._EXTENSIONS:
                candidate = self.base_dir / f"{stem}{ext}"
                if candidate.exists():
                    return candidate

        return self._get_fallback_track()

    def sync_state(self, app_state, force=False):
        if not self.available:
            return
        if not force and app_state == self._last_state:
            return

        self._last_state = app_state
        stems = (
            ("bgm_game", "game_music", "bgm", "musica")
            if app_state == "PLAYING"
            else ("bgm_menu", "menu_music", "bgm", "musica")
        )
        track = self._resolve_track(stems)
        if track is None:
            return

        if track == self._current_track and pygame.mixer.music.get_busy():
            pygame.mixer.music.set_volume(self.volume)
            return

        try:
            pygame.mixer.music.load(str(track))
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.play(loops=-1, fade_ms=700)
            self._current_track = track
        except pygame.error:
            self._current_track = None

    def toggle_mute(self):
        self.muted = not self.muted
        if not self.available:
            return

        pygame.mixer.music.set_volume(self.volume)
        if not self.muted and self._current_track and not pygame.mixer.music.get_busy():
            try:
                pygame.mixer.music.play(loops=-1, fade_ms=400)
            except pygame.error:
                pass

    def cycle_volume(self):
        if self.muted:
            self.muted = False
            self._vol_idx = 1
        else:
            self._vol_idx = (self._vol_idx + 1) % len(self._VOLUME_STEPS)
            if self._VOLUME_STEPS[self._vol_idx] == 0.0:
                self.muted = True

        if self.available:
            if not self.muted and self._current_track is None:
                self.sync_state(self._last_state or "HOME", force=True)
            pygame.mixer.music.set_volume(self.volume)

    def status_label(self):
        if not self.available:
            return "Audio: Dispositivo no detectado"
        if self._resolve_track(("bgm_menu", "bgm_game", "bgm", "musica")) is None:
            return "Música: Coloca un .mp3/.ogg en assets/audio/"
        if self.muted or self.volume == 0.0:
            return "Música de fondo (Tecla M): SILENCIADA"
        pct = int(round(self.volume * 100))
        return f"Música de fondo (Tecla M): ACTIVADA ({pct}%)"