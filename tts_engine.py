"""
Genera un archivo .wav a partir de texto usando Piper (TTS local, gratis).

Requiere:
  pip install piper-tts
  Descargar un modelo de voz en español desde
  https://rhasspy.github.io/piper-samples/ (ej. es_ES-davefx-medium)
  y su archivo .json de configuración asociado.
"""

import subprocess
import tempfile
import os


def synthesize(text: str, binary_path: str, voice_model_path: str, voice_config_path: str) -> str:
    """Devuelve la ruta del .wav generado (archivo temporal)."""
    out_path = tempfile.mktemp(suffix=".wav")

    cmd = [
        binary_path,
        "--model", voice_model_path,
        "--config", voice_config_path,
        "--output_file", out_path,
    ]

    result = subprocess.run(
        cmd,
        input=text.encode("utf-8"),
        capture_output=True,
    )

    if result.returncode != 0 or not os.path.exists(out_path):
        raise RuntimeError(
            f"Piper falló (código {result.returncode}): {result.stderr.decode(errors='ignore')}"
        )

    return out_path
