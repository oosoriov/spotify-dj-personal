"""
Panel web sencillo para iniciar/detener tu DJ personal sin tocar la Terminal.

Corre un servidor local (http://127.0.0.1:5005) con dos botones:
Iniciar / Detener, y muestra el estado + las últimas líneas de log en vivo.

Uso: python web_app.py
(o mejor, con doble click en 'Iniciar Radio.command')
"""

import os
import subprocess
import signal
from flask import Flask, render_template_string, jsonify

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")
LOG_STDOUT = os.path.join(BASE_DIR, "logs", "stdout.log")
LOG_STDERR = os.path.join(BASE_DIR, "logs", "stderr.log")
PYTHON_BIN = os.path.join(BASE_DIR, "venv", "bin", "python3")

os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)

app = Flask(__name__)
proceso = {"p": None}


def esta_corriendo() -> bool:
    p = proceso["p"]
    return p is not None and p.poll() is None


def leer_ultimas_lineas(path: str, n: int = 25) -> str:
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
    return "".join(lines[-n:])


PAGINA = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>DJ Personal</title>
<style>
  body { font-family: -apple-system, sans-serif; background:#111; color:#eee; padding:2rem; max-width:700px; margin:auto; }
  h1 { font-size:1.4rem; }
  .estado { padding:0.6rem 1rem; border-radius:8px; display:inline-block; margin-bottom:1rem; font-weight:bold; }
  .on { background:#1db95422; color:#1db954; border:1px solid #1db954; }
  .off { background:#88888822; color:#aaa; border:1px solid #888; }
  button { font-size:1rem; padding:0.7rem 1.4rem; border-radius:8px; border:none; cursor:pointer; margin-right:0.6rem; }
  .btn-start { background:#1db954; color:#000; }
  .btn-stop { background:#e33; color:#fff; }
  pre { background:#000; color:#9f9; padding:1rem; border-radius:8px; height:300px; overflow-y:auto; white-space:pre-wrap; font-size:0.8rem; }
</style>
</head>
<body>
  <h1>🎙️ DJ Personal — Radio Spotify</h1>
  <div id="estado" class="estado off">Cargando estado...</div>
  <div>
    <button class="btn-start" onclick="accion('start')">▶️ Iniciar</button>
    <button class="btn-stop" onclick="accion('stop')">⏹️ Detener</button>
  </div>
  <h3>Registro en vivo</h3>
  <pre id="log">...</pre>

<script>
async function refrescar() {
  const r = await fetch('/status');
  const data = await r.json();
  const estado = document.getElementById('estado');
  estado.textContent = data.corriendo ? '🟢 Al aire' : '⚪ Detenido';
  estado.className = 'estado ' + (data.corriendo ? 'on' : 'off');
  document.getElementById('log').textContent = data.log || '(sin actividad todavía)';
}
async function accion(cual) {
  await fetch('/' + cual, { method: 'POST' });
  await refrescar();
}
refrescar();
setInterval(refrescar, 3000);
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(PAGINA)


@app.route("/status")
def status():
    log = leer_ultimas_lineas(LOG_STDOUT) or leer_ultimas_lineas(LOG_STDERR)
    return jsonify({"corriendo": esta_corriendo(), "log": log})


@app.route("/start", methods=["POST"])
def start():
    if not esta_corriendo():
        with open(LOG_STDOUT, "a") as out, open(LOG_STDERR, "a") as err:
            proceso["p"] = subprocess.Popen(
                [PYTHON_BIN, MAIN_SCRIPT],
                cwd=BASE_DIR,
                stdout=out,
                stderr=err,
            )
    return jsonify({"ok": True})


@app.route("/stop", methods=["POST"])
def stop():
    p = proceso["p"]
    if p is not None and p.poll() is None:
        p.send_signal(signal.SIGINT)  # equivalente a Ctrl+C, permite apagado limpio
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
    return jsonify({"ok": True})


if __name__ == "__main__":
    print("📻 Panel web en http://127.0.0.1:5005")
    app.run(host="127.0.0.1", port=5005, debug=False)
