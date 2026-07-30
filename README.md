# 🎙️ Spotify DJ Personal

Tu propia radio personal: reproduce tus canciones con "Me Gusta" de Spotify
y, cada cierta cantidad de canciones, un locutor con voz sintética hace una
pausa para contarte la hora y desarrollar una noticia o el titular de un
boletín/RSS que tú elijas. Corre 100% local en tu computador — nada de
servicios en la nube de pago (Spotify aparte).

Pensado para que **cada persona lo configure con sus propios datos**: tus
Me Gusta, tus fuentes de RSS, tu voz, tu modelo de LLM local.

## Por qué está construido así

Spotify no entrega el audio crudo de las canciones vía API — solo permite
controlar la reproducción en un dispositivo Spotify real tuyo (Spotify
Connect). Por eso este proyecto **no transmite un stream público**; controla
tu propia sesión de Spotify y superpone segmentos hablados generados
localmente. Es una radio de un solo oyente: tú.

## Qué necesitas

- Cuenta de **Spotify Premium** (Spotify Connect no funciona con cuenta free)
- Python 3.9+
- [Ollama](https://ollama.com) corriendo localmente con algún modelo (el
  locutor usa un LLM local para redactar el guion — no se envía nada a APIs
  externas de pago)
- [Piper TTS](https://github.com/rhasspy/piper) para la voz — gratis, corre
  local, con voces en varios idiomas

## Instalación

### 1. Clona el repo

```bash
git clone https://github.com/TU_USUARIO/spotify-dj-personal.git
cd spotify-dj-personal
```

### 2. Crea tu app de Spotify

1. Ve a [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) → **Create app**
2. Agrega el Redirect URI: `http://127.0.0.1:8888/callback`
3. Marca **Web API** como API a usar
4. Copia el **Client ID** y **Client Secret** (Settings → View client secret)

### 3. Instala dependencias

```bash
python3 -m venv venv
source venv/bin/activate   # en Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install piper-tts
```

### 4. Descarga una voz de Piper

Ve a [rhasspy.github.io/piper-samples](https://rhasspy.github.io/piper-samples/),
elige una voz en tu idioma, y descarga los dos archivos (`.onnx` y
`.onnx.json`) a una carpeta `piper_voices/` dentro del proyecto.

### 5. Configura

```bash
cp config.example.yaml config.yaml
```

Edita `config.yaml` con:
- Tu `client_id` / `client_secret` de Spotify
- La ruta a tu voz de Piper
- El modelo de Ollama que tengas (`ollama list` para ver los tuyos)
- Tus propias **fuentes de contenido** en `content_sources` — agrega tantas
  categorías como quieras (ciencia, tus boletines favoritos, noticias
  locales). Cada una es la URL RSS pública de un sitio:
  - Substack: `https://NOMBRE.substack.com/feed`
  - WordPress: `https://sitio.com/feed/`
  - Cualquier sitio con RSS estándar

El locutor va rotando entre las categorías que definas, una por segmento.

### 6. Corre

Asegúrate de tener Spotify abierto con algo listo para reproducir, luego:

```bash
python main.py
```

La primera vez se abrirá el navegador para autorizar tu app de Spotify.

### Panel web (opcional, sin usar la terminal)

```bash
pip install -r requirements.txt   # incluye Flask
python web_app.py
```

Abre `http://127.0.0.1:5005` en tu navegador para iniciar/detener con
botones y ver el registro en vivo. En macOS puedes crear un `.command` que
active el venv y abra el navegador automáticamente con doble click.

## Configuración disponible (`config.yaml`)

| Campo | Qué hace |
|---|---|
| `spotify.device_name` | Nombre exacto del dispositivo Spotify a usar. Vacío = el activo. |
| `dj.songs_between_segments` | Cada cuántas canciones habla el locutor. |
| `dj.refresh_days` | Cada cuántos días reconsulta tus Me Gusta (para incluir canciones nuevas). |
| `dj.acento` | Cómo se describe el tono/país del locutor en el prompt del LLM. |
| `content_sources` | Lista abierta de categorías de contenido con sus feeds RSS. |
| `content.dedupe_window_hours` | Ventana para no repetir el mismo titular. |

## Limitaciones

- Es de un solo oyente — no genera un stream público (a diferencia de
  proyectos como [subwave](https://github.com/perminder-klair/subwave), que
  usan tu propia biblioteca de archivos en vez de controlar Spotify).
- Requiere Spotify Premium.
- La API de recomendaciones de Spotify fue descontinuada para apps nuevas en
  2024, así que el descubrimiento de música nueva se limita a tus Me Gusta.

## Licencia

MIT — usa, modifica y comparte libremente.
