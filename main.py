"""
DJ personal de Spotify — orquestador principal.

Flujo:
  1. Carga tus Liked Songs.
  2. Arma una cola aleatoria (con variedad de artistas) y la reproduce en tu
     dispositivo Spotify.
  3. Cada N canciones (config: dj.songs_between_segments):
       - pausa Spotify
       - genera un guion (hora + noticia de ciencia) vía Ollama local
       - lo convierte a audio con Piper
       - lo reproduce por la salida de audio
       - reanuda Spotify

Correr:
    python main.py

Detener: Ctrl+C (o vía LaunchAgent, ver README.md)
"""

from __future__ import annotations

import json
import os
import random
import sys
import time
from datetime import datetime

import pytz
import yaml

from spotify_client import SpotifyClient
from news_fetcher import fetch_candidate_headlines, pick_unseen_headline
from script_writer import build_segment_text
from tts_engine import synthesize
from player import play_wav_blocking


def load_config(path: str = "config.yaml") -> dict:
    if not os.path.exists(path):
        sys.exit(
            f"No encuentro {path}. Copia config.example.yaml a config.yaml "
            "y completa tus datos antes de correr esto."
        )
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_state(state_path: str) -> dict:
    if os.path.exists(state_path):
        with open(state_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"seen_news_titles": [], "played_uris": [], "last_refresh_ts": 0}


def save_state(state_path: str, state: dict):
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def refresh_due(state: dict, refresh_days: float) -> bool:
    last = state.get("last_refresh_ts", 0)
    return (time.time() - last) >= refresh_days * 86400


def build_queue(liked_songs: list[dict], already_played: set, size: int = 60) -> list[str]:
    """Arma una cola aleatoria evitando repetir el mismo artista seguido."""
    pool = [s for s in liked_songs if s["uri"] not in already_played] or liked_songs
    random.shuffle(pool)

    queue, last_artist = [], None
    for song in pool:
        artist = song["artists"][0] if song["artists"] else None
        if artist == last_artist and len(queue) < len(pool):
            continue  # evita dos seguidas del mismo artista
        queue.append(song["uri"])
        last_artist = artist
        if len(queue) >= size:
            break
    return queue


def run_dj_segment(cfg: dict, sp: SpotifyClient, state: dict, device_id: str):
    print("🎙️  Pausando música para el segmento hablado...")
    sp.pause()

    tz = pytz.timezone(cfg["dj"]["timezone"])
    hora = datetime.now(tz).strftime("%H:%M")

    # Alterna entre ciencia y Substack en cada pausa, para variedad
    segment_count = state.get("segment_count", 0)
    state["segment_count"] = segment_count + 1

    fuentes = cfg.get("content_sources", [])
    if not fuentes:
        # Compatibilidad con configs viejas (news + substack fijos)
        fuentes = [
            {"label": "esta noticia", "feeds": cfg.get("news", {}).get("rss_feeds", [])},
            {"label": "una entrada reciente de uno de tus boletines", "feeds": cfg.get("substack", {}).get("feeds", [])},
        ]
    fuentes = [f for f in fuentes if f.get("feeds")]  # ignora fuentes sin feeds configurados

    if not fuentes:
        titular, resumen, tipo = "no hay fuentes de contenido configuradas todavía", "", "un aviso"
    else:
        idx = segment_count % len(fuentes)
        fuente = fuentes[idx]
        feeds = fuente["feeds"]
        tipo = fuente.get("label", "esta noticia")
        seen_key = f"seen_titles_{idx}"

        dedupe_hours = cfg.get("content", {}).get("dedupe_window_hours", 12)
        candidates = fetch_candidate_headlines(feeds)
        seen = set(state.get(seen_key, []))
        headline = pick_unseen_headline(candidates, seen, dedupe_hours)

        if headline:
            titular = headline["title"]
            resumen = headline.get("content") or headline.get("summary", "")
            state.setdefault(seen_key, []).append(titular)
            state[seen_key] = state[seen_key][-100:]
        else:
            titular, resumen = "no encontré novedades por ahora", ""

    texto = build_segment_text(
        hora, titular, resumen,
        cfg["ollama"]["host"], cfg["ollama"]["model"],
        tipo=tipo,
        acento=cfg["dj"].get("acento", "genérico"),
    )
    print(f"📝 Guion: {texto}")

    wav_path = synthesize(
        texto,
        cfg["piper"]["binary_path"],
        cfg["piper"]["voice_model_path"],
        cfg["piper"]["voice_config_path"],
    )
    play_wav_blocking(wav_path)

    refresh_days = cfg["dj"].get("refresh_days", 7)
    if refresh_due(state, refresh_days):
        print("🔄 Toca refresco semanal: reconsultando tus Me Gusta...")
        liked = sp.fetch_liked_songs()
        if liked:
            already_played = set(state.get("played_uris", []))
            queue_size = cfg["dj"].get("queue_size", 60)
            queue = build_queue(liked, already_played, size=queue_size)
            sp.play_uris(queue, device_id=device_id)
            state["last_refresh_ts"] = time.time()
            print(f"   {len(liked)} canciones en tu Me Gusta ahora. Cola renovada.")
        else:
            print("   No pude traer tus Me Gusta, reanudo sin renovar.")
            sp.resume()
    else:
        print("▶️  Reanudando música...")
        sp.resume()


def main():
    cfg = load_config()
    state_path = cfg["state"]["state_file"]
    state = load_state(state_path)

    sp = SpotifyClient(cfg)
    device_id = sp.wait_until_device_ready()
    if not device_id:
        sys.exit(
            "No encontré ningún dispositivo Spotify activo. Abre Spotify en "
            "tu Mac/celular y deja algo listo para reproducir, luego reintenta."
        )

    print("🎵 Trayendo tus Liked Songs...")
    liked = sp.fetch_liked_songs()
    if not liked:
        sys.exit("No encontré canciones en tu Me Gusta.")
    print(f"   {len(liked)} canciones encontradas.")

    if not state.get("last_refresh_ts"):
        state["last_refresh_ts"] = time.time()  # primera vez: cuenta desde ahora

    already_played = set(state.get("played_uris", []))
    queue_size = cfg["dj"].get("queue_size", 60)
    queue = build_queue(liked, already_played, size=queue_size)
    sp.play_uris(queue, device_id=device_id)

    songs_since_segment = 0
    last_uri = None
    poll = cfg["dj"]["poll_interval_seconds"]
    n_between = cfg["dj"]["songs_between_segments"]

    print("📻 Al aire. Ctrl+C para detener.")
    try:
        while True:
            time.sleep(poll)
            finished, current_state = sp.is_track_finished_or_none(last_uri)
            if not current_state or not current_state.get("item"):
                continue

            current_uri = current_state["item"]["uri"]
            if current_uri != last_uri:
                last_uri = current_uri
                songs_since_segment += 1
                state.setdefault("played_uris", []).append(current_uri)
                state["played_uris"] = state["played_uris"][-500:]
                save_state(state_path, state)

                if songs_since_segment >= n_between:
                    run_dj_segment(cfg, sp, state, device_id)
                    save_state(state_path, state)
                    songs_since_segment = 0
                    last_uri = None  # para no contar el segmento como canción

    except KeyboardInterrupt:
        print("\n👋 Deteniendo el DJ. Nos vemos.")


if __name__ == "__main__":
    main()
