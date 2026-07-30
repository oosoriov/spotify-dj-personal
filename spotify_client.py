"""
Wrapper delgado sobre spotipy para:
  - autenticarse (Authorization Code flow, token cacheado en disco)
  - traer tus Liked Songs
  - controlar reproducción (pausar / reanudar / saltar / transferir a un
    dispositivo Spotify Connect)

Nota importante: Spotify NO entrega el audio crudo de las canciones vía API.
Este cliente controla la reproducción en un dispositivo Spotify real tuyo
(tu Mac, tu iPhone, un altavoz) — no genera un stream propio. Por eso este
proyecto es "solo para ti" (un dispositivo a la vez), no una radio pública.
"""

from __future__ import annotations

import time
import spotipy
from spotipy.oauth2 import SpotifyOAuth


class SpotifyClient:
    def __init__(self, cfg: dict):
        sp_cfg = cfg["spotify"]
        self.sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=sp_cfg["client_id"],
                client_secret=sp_cfg["client_secret"],
                redirect_uri=sp_cfg["redirect_uri"],
                scope=sp_cfg["scopes"],
                cache_path=".spotify_token_cache",
                open_browser=True,
            )
        )
        self.device_name = sp_cfg.get("device_name") or None
        self._device_id = None

    # ---------- dispositivo ----------

    def resolve_device_id(self) -> str | None:
        """Encuentra el device_id a usar (por nombre, o el activo)."""
        devices = self.sp.devices().get("devices", [])
        if not devices:
            return None

        if self.device_name:
            for d in devices:
                if d["name"] == self.device_name:
                    self._device_id = d["id"]
                    return self._device_id

        active = [d for d in devices if d.get("is_active")]
        if active:
            self._device_id = active[0]["id"]
            return self._device_id

        # si nada está activo, usa el primero disponible
        self._device_id = devices[0]["id"]
        return self._device_id

    # ---------- me-gusta ----------

    def fetch_liked_songs(self) -> list[dict]:
        """Trae todas tus canciones con 'Me gusta', paginando."""
        songs = []
        limit = 50
        offset = 0
        while True:
            page = self.sp.current_user_saved_tracks(limit=limit, offset=offset)
            items = page.get("items", [])
            if not items:
                break
            for it in items:
                track = it["track"]
                if not track:
                    continue
                songs.append(
                    {
                        "uri": track["uri"],
                        "name": track["name"],
                        "artists": [a["name"] for a in track["artists"]],
                        "album": track["album"]["name"],
                        "added_at": it.get("added_at"),
                    }
                )
            offset += limit
            if len(items) < limit:
                break
        return songs

    # ---------- estado / control ----------

    def get_playback_state(self) -> dict | None:
        return self.sp.current_playback()

    def is_track_finished_or_none(self, last_track_uri: str | None) -> tuple[bool, dict | None]:
        """Heurística simple: compara el URI actual con el último visto."""
        state = self.get_playback_state()
        if not state or not state.get("item"):
            return True, None
        current_uri = state["item"]["uri"]
        finished = last_track_uri is not None and current_uri != last_track_uri
        return finished, state

    def play_uris(self, uris: list[str], device_id: str | None = None):
        device_id = device_id or self._device_id or self.resolve_device_id()
        self.sp.start_playback(device_id=device_id, uris=uris)

    def pause(self, device_id: str | None = None):
        device_id = device_id or self._device_id
        try:
            self.sp.pause_playback(device_id=device_id)
        except spotipy.exceptions.SpotifyException:
            pass  # ya podría estar pausado

    def resume(self, device_id: str | None = None):
        device_id = device_id or self._device_id
        self.sp.start_playback(device_id=device_id)

    def next_track(self, device_id: str | None = None):
        device_id = device_id or self._device_id
        self.sp.next_track(device_id=device_id)

    def wait_until_device_ready(self, retries: int = 10, delay: float = 1.5) -> str | None:
        for _ in range(retries):
            dev = self.resolve_device_id()
            if dev:
                return dev
            time.sleep(delay)
        return None
