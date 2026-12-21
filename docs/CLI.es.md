# Shuttle Codec — Referencia de la CLI

🌐 **English:** [CLI.md](CLI.md)

Shuttle Codec tambien es un front-end de FFmpeg sin interfaz. La CLI usa el
mismo motor que la aplicacion de escritorio, pero **no importa PyQt5** y nunca
necesita pantalla, asi que funciona en servidores, runners de CI, tareas cron y
granjas de render.

```bash
shuttle-codec convert clip.mp4 --preset youtube_1080p
shuttle-codec probe clip.mp4 --json
shuttle-codec doctor
```

---

## 1. Invocacion

Tras instalar el paquete (`pip install -e .`) el comando `shuttle-codec` queda
en el `PATH`. Una copia del codigo fuente siempre puede ejecutar el modulo:

```bash
python -m src.cli convert clip.mp4 --preset youtube_1080p
```

Ejecutar `shuttle-codec` sin argumentos abre la GUI (Qt se importa de forma
perezosa solo en ese caso).

### Opciones globales

| Opcion | Significado |
|--------|-------------|
| `--version` | Muestra `shuttle-codec <version>` y termina. |
| `--lang {en,es}` | Idioma de mensajes y nombres de presets. Por defecto `SHUTTLE_LANG` o ingles. |

### Codigos de salida

| Codigo | Significado |
|--------|-------------|
| `0` | Todo correcto. |
| `1` | Una conversion fallo en ejecucion, o `probe`/`doctor` no pudieron leer el entorno. |
| `2` | Argumentos invalidos, formato/preset desconocido, entrada inexistente u otro error de validacion. |

La CLI escribe resultados en stdout y errores en stderr, por lo que se combina
con la redireccion normal del shell.

---

## 2. `convert`

```text
shuttle-codec convert ENTRADA [ENTRADA ...] [opciones]
```

Cada entrada se valida y su comando se construye **antes** de ejecutar nada. Si
una entrada no es valida, no se convierte ninguna. El modo se detecta solo:

| Entrada | Modo |
|---------|------|
| `.png`, `.jpg`, `.webp`, `.bmp`, `.tiff` | Conversion de imagen |
| Video con pista de audio | Conversion de video (conserva audio) |
| Archivo solo de audio | Conversion de audio |
| Cualquier video con `--extract-audio` | Extraccion de audio |
| Cualquier video con `--frame-at TIEMPO` | Exportar un fotograma |

### Nombres de salida

- `-o ARCHIVO` escribe exactamente ahi (una sola entrada).
- `-d CARPETA` (o `-o CARPETA` con varias entradas) escribe
  `<nombre>_shuttle<ext>` dentro de esa carpeta.
- Sin ninguna de las dos, la salida va junto a cada entrada.
- Los nombres generados nunca sobrescriben un archivo existente ni otro elemento
  del mismo lote: `clip_shuttle.mp4`, `clip_shuttle_1.mp4`, ...
- Las rutas explicitas de `-o` se respetan tal cual y pueden sobrescribir.

### Opciones de video

| Opcion | Descripcion |
|--------|-------------|
| `--format FORMATO` | Etiqueta o alias de video. Ver la tabla siguiente. |
| `--preset ID` | Preset por caso de uso (ver `shuttle-codec presets`). |
| `--crf N` | Calidad constante; menor es mejor. El rango depende del codec. |
| `--encoder-preset NOMBRE` | `ultrafast` ... `veryslow`. AV1 y VP9 se traducen a sus controles nativos. |
| `--resolution VALOR` | `1080p`, `720p`, `4k`, `1280x720`, `1920:1080` u `Original`. |
| `--fps VALOR` | Fotogramas por segundo de salida, p. ej. `30`, `23.976` u `Original`. |
| `--target-size MB` | Calcula el bitrate para acercarse a un tamano en MB. |
| `--colors N` | Tamano de paleta GIF (2-256). |
| `--copy-video` | Remuxea el video sin recodificar. |
| `--hw-accel` | Usa codificador por hardware si esta disponible. |
| `--hw-decode` | Decodifica en GPU cuando se puede (`-hwaccel auto`). |
| `--faststart` | Mueve el indice de MP4/MOV al inicio. |
| `--strip-metadata` | Elimina etiquetas y capitulos del contenedor. |
| `--trim INICIO-FIN` | Recorta un segmento, p. ej. `10-25` o `00:01:00-00:02:30`. |

### Opciones de audio

| Opcion | Descripcion |
|--------|-------------|
| `--no-audio` | Descarta la pista de audio. |
| `--keep-audio` / `--no-keep-audio` | Conserva o descarta el audio explicitamente. |
| `--copy-audio` | Copia el audio sin recodificar cuando el contenedor admite el codec de origen. |
| `--audio-codec CODEC` | Codificador para salidas de video (por defecto `aac`). |
| `--audio-bitrate RATE` | p. ej. `192k`, `320k` o `auto`. |
| `--sample-rate HZ` | p. ej. `48000`. |
| `--channels N` | `1` (mono) o `2` (estereo). |
| `--loudnorm` | Normalizacion EBU R128 a `-16 LUFS`. Fuerza recodificar el audio. |
| `--extract-audio` | Guarda solo la pista de audio. |
| `--audio-format FORMATO` | Formato para entradas de audio y extraccion (por defecto `MP3`). |

### Opciones de imagen

| Opcion | Descripcion |
|--------|-------------|
| `--image-format FORMATO` | `png`, `jpg`, `webp`, `bmp`, `tiff`. |
| `--quality N` | Calidad de imagen 1-100 (por defecto `92`). |
| `--frame-at TIEMPO` | Exporta un fotograma en un instante (segundos o `HH:MM:SS`). |
| `--resolution VALOR` | Redimensiona con filtro Lanczos. |

### Opciones de ejecucion

| Opcion | Descripcion |
|--------|-------------|
| `-j, --jobs N` | Convierte N archivos en paralelo (por defecto `1`). |
| `--dry-run` | Imprime los comandos de FFmpeg y termina sin convertir. |
| `-q, --quiet` | Solo muestra errores. |

### Alias de formato

| Alias | Salida |
|-------|--------|
| `h264`, `mp4` | MP4 (H.264) |
| `h265`, `hevc`, `mp4-h265` | MP4 (H.265) |
| `av1`, `mp4-av1` | MP4 (AV1) |
| `webm`, `vp9`, `webm-vp9` | WebM (VP9) |
| `webm-av1` | WebM (AV1) |
| `mkv`, `mkv-h264` | MKV (H.264) |
| `mkv-h265` | MKV (H.265) |
| `mov` | MOV (H.264) |
| `prores`, `mov-prores` | MOV (ProRes 422 HQ) |
| `avi` | AVI |
| `gif` | GIF |

Tambien se aceptan las etiquetas (`"MP4 (AV1)"`, `"MOV (ProRes)"`, ...) sin
distinguir mayusculas, y la extension del archivo (`.mkv`, `mp4`, ...).

### Alias de audio

`mp3`, `aac`, `wav`, `flac`, `ogg`/`vorbis`, `m4a`, `wma`, `opus`, `alac`,
`aiff`, `ac3`.

### Ejemplos

```bash
# YouTube 1080p con el preset ajustado (incluye faststart)
shuttle-codec convert clip.mp4 --preset youtube_1080p

# Codec moderno, 1080p, faststart y metadatos limpios
shuttle-codec convert clip.mov --format av1 --resolution 1080p \
  --crf 32 --encoder-preset fast --faststart --strip-metadata -o clip-av1.mp4

# Master ProRes para edicion
shuttle-codec convert clip.mp4 --format prores -o clip-master.mov

# Recorta y normaliza una grabacion de movil
shuttle-codec convert entrada.mp4 --trim 00:00:05-00:01:05 --loudnorm -o limpio.mp4

# Extrae audio Opus mono a 48 kHz
shuttle-codec convert charla.mp4 --extract-audio --audio-format opus \
  --bitrate 96k --sample-rate 48000 --channels 1 -o charla.opus

# Exporta un fotograma en 1:05 como JPG
shuttle-codec convert clip.mp4 --frame-at 1:05 --image-format jpg \
  --quality 90 -o poster.jpg

# Remuxea a MKV sin tocar el video
shuttle-codec convert clip.mp4 --format mkv --copy-video -o clip.mkv

# Comprime a unos 25 MB
shuttle-codec convert clip.mp4 --target-size 25 -o pequeno.mp4

# Lote: 4 trabajos en paralelo, nombres generados en ./out
shuttle-codec convert *.mov -d out -j 4 --preset web_720p

# Inspecciona lo que se ejecutaria (no codifica nada)
shuttle-codec convert clip.mp4 --format av1 --dry-run
```

> **Hardware:** `--hw-accel` usa NVENC/AMF/QSV cuando FFmpeg informa de un
> codificador compatible. Si falla en ejecucion, la CLI reintenta el trabajo en
> la CPU automaticamente, igual que la GUI. `--hw-decode` solo afecta a la
> decodificacion y vuelve a software de forma transparente.

---

## 3. `probe`

```bash
shuttle-codec probe clip.mp4
shuttle-codec probe clip.mp4 --json
```

La salida legible muestra nombre, tamano, codecs de video/audio, dimensiones,
duracion, bitrate, FPS y frecuencia/canales de audio. `--json` emite el mismo
resumen como objeto JSON estable, listo para `jq`, scripts o paneles.

```json
{
  "filename": "clip.mp4",
  "size_mb": 42.1,
  "video_codec": "h264",
  "audio_codec": "aac",
  "width": 1920,
  "height": 1080,
  "duration": 83.2,
  "duration_str": "00:01:23",
  "bitrate": 4100,
  "fps": 29.97,
  "audio_sample_rate": 48000,
  "audio_channels": 2
}
```

---

## 4. `formats`

```bash
shuttle-codec formats
shuttle-codec formats --json
```

Lista todas las salidas de video, audio e imagen con su extension y codec de
FFmpeg. `--json` devuelve `{"video": {...}, "audio": {...}, "image": {...}}`
para herramientas que validan la entrada del usuario antes de llamar a
`convert`.

---

## 5. `presets`

```bash
shuttle-codec presets
shuttle-codec presets --json
```

Lista los presets por caso de uso con su etiqueta y descripcion traducidas. Los
ids son los valores que acepta `--preset`:

`youtube_1080p`, `youtube_4k`, `tiktok`, `whatsapp`, `telegram`, `discord`,
`twitter_gif`, `web_720p`, `high_quality`, `small_size`.

---

## 6. `doctor`

```bash
shuttle-codec doctor
shuttle-codec doctor --json
```

Informa de la version de Shuttle Codec, version de Python, plataforma, rutas y
disponibilidad de FFmpeg/FFprobe, version de FFmpeg y codificador por hardware
detectado (NVENC/AMF/QSV). El codigo de salida `0` significa que ambos binarios
son usables; `1` indica que falta algo.

Usalo como primer paso de un job de CI o cuando una conversion falla antes de
empezar.

---

## 7. Recetas de automatizacion

### PowerShell (Windows)

```powershell
Get-ChildItem *.mov | ForEach-Object {
  shuttle-codec convert $_.FullName --preset web_720p -d ".\out"
}
```

### Bash (Linux/macOS)

```bash
find ./grabaciones -name '*.mp4' -print0 |
  xargs -0 -I{} shuttle-codec convert {} --preset web_720p -d ./out
```

### Prueba rapida en CI

```bash
shuttle-codec doctor --json
shuttle-codec convert muestra.mp4 --trim 0-2 --encoder-preset ultrafast -q -o /tmp/out.mp4
```

### Nombres de preset legibles por maquina

```bash
shuttle-codec presets --json | jq -r 'keys[]'
```

---

## 8. Notas y limitaciones

- FFmpeg y FFprobe deben estar disponibles: embebidos junto a la aplicacion, en
  el `PATH` o descargados con `python download_ffmpeg.py`.
- La CLI es **sin estado**: no lee los ajustes de la GUI (el idioma viene de
  `--lang`/`SHUTTLE_LANG` y los nombres de salida son deterministas).
- `--copy-video` es un remux: si el contenedor destino no admite el codec de
  origen, FFmpeg rechaza el comando. Es intencionado: la CLI nunca recodifica en
  silencio cuando pediste una copia.
- `--target-size` necesita una duracion legible; sin ella el trabajo cae a
  calidad constante, igual que en la GUI.
- Las lineas de progreso solo se dibujan cuando stdout es una terminal. La
  salida redirigida queda limpia para logs; los fallos siempre imprimen las
  ultimas lineas de FFmpeg en stderr.

---

Consulta tambien la [guia de usuario](USER_GUIDE.es.md), la [solucion de
problemas](TROUBLESHOOTING.es.md) y la [arquitectura](ARCHITECTURE.md).
