"""
Usa tu Ollama local (qwen2.5:7b) para redactar el guion que va a leer el
locutor: hora actual + una noticia de ciencia, en tono radial breve.

Usar Ollama local en vez de una API en la nube evita costos y mantiene todo
el pipeline corriendo en tu Mac, igual que tu setup de BrainOscar.
"""

import requests


PROMPT_TEMPLATE = """Eres el locutor de una radio personal en español ({acento}).
Tu tono es cercano, natural, como radio FM, sin exagerar el entusiasmo.

Escribe un segmento hablado de radio (unas 8-10 frases, ~45-60 segundos al
leerlo) que:
1. Mencione la hora actual: {hora}
2. Desarrolle {tipo} con algo de profundidad: no lo resumas en una sola
   frase, cuenta las 2-3 ideas clave o el punto más interesante con algo de
   contexto, como si se lo explicaras a un amigo. Usa tus propias palabras,
   sin citar textual.

Título de referencia: "{titular}"
Contenido de referencia: "{resumen}"

No uses markdown, ni emojis, ni menciones que eres una IA. Solo el texto que
se leerá en voz alta, listo para TTS.
"""


def build_segment_text(hora: str, titular: str, resumen: str, ollama_host: str, model: str,
                        tipo: str = "esta noticia", acento: str = "genérico") -> str:
    prompt = PROMPT_TEMPLATE.format(hora=hora, tipo=tipo, titular=titular, resumen=resumen[:2500], acento=acento)
    try:
        resp = requests.post(
            f"{ollama_host}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        text = resp.json().get("response", "").strip()
        if text:
            return text
    except Exception:
        pass

    # Fallback si Ollama no responde: algo simple igual sale al aire
    return f"Son las {hora}. Y en ciencia: {titular}."
