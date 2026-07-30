"""
Trae una noticia de ciencia reciente (en español) desde feeds RSS,
evitando repetir lo mismo dentro de una ventana de horas.
"""

from __future__ import annotations

import re
import time
import feedparser


def _limpiar_html(texto: str) -> str:
    """Quita etiquetas HTML básicas para dejar solo texto plano."""
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def _parse_entry(entry) -> dict:
    contenido_completo = ""
    if entry.get("content"):
        try:
            contenido_completo = entry["content"][0].get("value", "")
        except (IndexError, AttributeError, KeyError):
            contenido_completo = ""

    return {
        "title": entry.get("title", "").strip(),
        "summary": _limpiar_html(entry.get("summary", "")),
        "content": _limpiar_html(contenido_completo),
        "link": entry.get("link", ""),
        "published_parsed": entry.get("published_parsed"),
    }


def fetch_candidate_headlines(rss_feeds: list[str], max_per_feed: int = 5) -> list[dict]:
    candidates = []
    for url in rss_feeds:
        try:
            feed = feedparser.parse(url)
        except Exception:
            continue
        for entry in feed.entries[:max_per_feed]:
            parsed = _parse_entry(entry)
            if parsed["title"]:
                candidates.append(parsed)
    return candidates


def pick_unseen_headline(candidates: list[dict], seen_titles: set, dedupe_hours: int) -> dict | None:
    """Devuelve la primera noticia no vista recientemente."""
    now = time.time()
    for item in candidates:
        if item["title"] in seen_titles:
            continue
        return item
    return None
