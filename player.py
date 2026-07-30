"""
Reproduce un .wav en la salida de audio por defecto del Mac usando `afplay`
(viene preinstalado en macOS). Bloquea hasta que termina de sonar.
"""

import subprocess
import os


def play_wav_blocking(path: str, cleanup: bool = True):
    subprocess.run(["afplay", path], check=False)
    if cleanup and os.path.exists(path):
        os.remove(path)
