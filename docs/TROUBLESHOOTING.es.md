# Solución de problemas y preguntas frecuentes

🌐 **English:** [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

Antes de nada: el panel **Registro** de la parte inferior contiene el comando
exacto de FFmpeg y su salida. Cuando informes de un problema, pulsa
**🐞 Reportar** para adjuntar esa información automáticamente.

---

## La aplicación no arranca (Windows)

- **«Windows protegió tu PC»** — es SmartScreen en compilaciones sin firmar.
  Pulsa *Más información* → *Ejecutar de todas formas*, o usa el instalador
  firmado del proyecto.
- **No pasa nada al hacer doble clic** — ejecútalo desde una terminal
  (`.\shuttle-codec.exe`) para ver el error. A veces el antivirus pone en
  cuarentena los ejecutables recién creados con PyInstaller; permite el archivo
  e inténtalo de nuevo.
- **La ventana se ve diminuta o borrosa** — la aplicación activa el escalado
  HiDPI de Qt. En configuraciones con varios monitores y factores de escala
  distintos, cierra la sesión de Windows y vuelve a entrar.

## macOS: «shuttle-codec está dañado y no se puede abrir»

Gatekeeper bloquea binarios sin firmar o en cuarentena. Compílalo desde el
código o quita el atributo de cuarentena:

```bash
xattr -dr com.apple.quarantine ./shuttle-codec
```

## Linux: el AppImage no arranca

```bash
chmod +x shuttle-codec-x86_64.AppImage
./shuttle-codec-x86_64.AppImage
```

Si no hay FUSE disponible (habitual en contenedores), ejecútalo con
`--appimage-extract-and-run`.

Si el release que has descargado no trae AppImage (se compila best-effort), usa
el binario `shuttle-codec` del mismo release: dale permisos con `chmod +x` y
ejecútalo, es la misma aplicación.

## «FFmpeg: ✗» en la cabecera

Shuttle Codec busca los binarios en este orden:

1. `resources/bin/` junto a la aplicación (las compilaciones incluyen FFmpeg ahí).
2. Tu `PATH` del sistema.

Si no los encuentra, instala FFmpeg (`winget install Gyan.FFmpeg`,
`brew install ffmpeg`, `sudo apt install ffmpeg`) o ejecuta
`python download_ffmpeg.py` en una copia del código fuente.

## La aceleración por hardware falla o está en gris

- La casilla solo aparece cuando FFmpeg informa de un codificador usable
  (NVENC/AMF/QSV); la cabecera indica cuál se detectó, incluidos codificadores
  AV1 por hardware cuando están disponibles.
- Si la codificación falla igualmente, Shuttle Codec **reintenta en la CPU
  automáticamente** y deja un aviso en el registro. Es la causa más común de
  «mis conversiones siempre fallaban» y ya está resuelta.
- La **decodificación por hardware** es una casilla opcional aparte
  (`-hwaccel auto`); solo afecta a la decodificación y vuelve a software de forma
  transparente.
- Para forzar la CPU, simplemente deja la casilla desmarcada.

## El tamaño del archivo no coincide con la estimación

La estimación `📏 ≈` es una aproximación calibrada con H.264 CRF 23 a 30 fps. La
complejidad manda: una pantalla estática ocupa mucho menos que una escena con
movimiento. Si necesitas un límite duro, usa **Tamaño objetivo**: ese modo
calcula el bitrate a partir del tamaño que pides.

## El tamaño objetivo no cambia nada

Ese modo necesita la duración para derivar el bitrate. Si FFprobe no puede leerla
(contenedores raros, imágenes, cabeceras corruptas), la conversión cae a CRF y el
registro lo indica. Recodificar el archivo primero suele arreglar los metadatos:
`ffmpeg -i roto.mkv -c copy arreglado.mp4`.

## «Hay una conversión en curso. ¿Cancelar y salir?» al cerrar

Shuttle Codec pregunta antes de matar un trabajo en marcha. Con *Sí* se cancela
el proceso de FFmpeg; el archivo parcial se borra antes de un reintento, pero una
conversión cancelada deja lo que FFmpeg hubiera escrito: bórralo si no lo quieres.

## ¿Dónde se guardan mis ajustes? ¿Cómo los reinicio?

En el almacén de ajustes de Qt:

- Windows: clave del registro `HKCU\Software\ShuttleCodec`
- macOS: `~/Library/Preferences/com.ShuttleCodec.ShuttleCodec.plist`
- Linux: `~/.config/ShuttleCodec.conf`

Borra esa clave/archivo para tener un estado limpio como en el primer arranque.

## La cola de lote aparece vacía al reiniciar

La cola se restaura de la sesión anterior, pero los archivos que ya no existen
(renombrados, movidos, disco externo desconectado) se ignoran en silencio. La
cola es una simple lista de rutas: si prefieres automatizarlo, puedes convertir
esos archivos por línea de comandos con FFmpeg.

## ¿Se puede usar desde la línea de comandos?

Sí. El paquete incluye una CLI completa sin interfaz que comparte motor y presets
con la GUI y no necesita pantalla:

```bash
pip install -e .
shuttle-codec convert clip.mp4 --preset youtube_1080p
shuttle-codec probe clip.mp4 --json
shuttle-codec doctor
```

Ejecuta `shuttle-codec --help` o consulta la [referencia de la CLI](CLI.es.md)
para todas las opciones. El comando exacto de FFmpeg sigue apareciendo en el
panel Registro de la GUI.

## ¿Sube mis archivos o recoge datos?

No. La aplicación no hace ninguna petición de red: el único acceso a la red
ocurre al compilar, al descargar FFmpeg. La versión, el sistema y el registro
solo se envían si pulsas **Reportar** y envías tú mismo la incidencia en GitHub.
La CLI también es totalmente local y sin estado.

## Formatos soportados

- **Vídeo de salida**: MP4 (H.264, H.265, **AV1**), MKV (H.264, H.265), AVI,
  MOV (H.264, **ProRes 422 HQ**), WebM (VP9, **AV1**), GIF
- **Audio de salida**: MP3, AAC, WAV, FLAC, OGG (Vorbis), M4A, WMA, **Opus**,
  **ALAC**, **AIFF**, **AC3**
- **Imagen de salida**: PNG, JPG, WebP, BMP, TIFF (además de exportar un
  fotograma de un vídeo)
- **Entrada**: cualquiera que FFmpeg pueda decodificar (cientos de contenedores y
  códecs)

## ¿Cómo quito los metadatos o normalizo el volumen?

- **Limpiar metadatos** (casilla en modo experto o `--strip-metadata`) añade
  `-map_metadata -1` y elimina etiquetas, datos GPS y capítulos en video, audio,
  extracción e imagen.
- **Normalizar volumen** (`--loudnorm`) aplica ganancia EBU R128 a `-16 LUFS`.
  Fuerza recodificar el audio, porque el análisis de sonoridad no puede
  ejecutarse sobre una copia directa.
- **Faststart** (`--faststart`, activado por defecto en los presets MP4) mueve el
  índice al inicio de archivos MP4/MOV para que el navegador empiece a reproducir
  antes. No afecta a MKV/WebM/AVI.

## ¿Por qué falla «Copiar vídeo» o no cambia nada?

«Copiar vídeo» es un remux real: nunca recodifica. El contenedor destino debe
aceptar el codec de origen (por ejemplo, H.264 dentro de MP4, MKV o MOV). Si
FFmpeg rechaza la combinación, elige un contenedor compatible o desactiva la
opción. Cuando funciona, el tamaño y la duración coinciden con el origen y la
operación es casi instantánea. La normalización de volumen sigue recodificando el
audio aunque se pida copiarlo.

## ¿Por qué AV1 es lento o ProRes ocupa tanto?

- **AV1** con SVT-AV1 prioriza compresión frente a velocidad. Usa un preset más
  rápido, aceleración por hardware cuando se detecte un codificador AV1 en GPU o
  un clip corto para pruebas. El fallback automático a CPU sigue aplicándose si
  AV1 por hardware falla.
- **ProRes 422 HQ** es un formato intermedio de edición/masterización, no de
  entrega: los archivos son grandes por diseño y no usa calidad (CRF). Para
  publicar elige H.264, H.265 o AV1.

## La CLI dice que falta FFmpeg

Ejecuta `shuttle-codec doctor`; muestra las rutas resueltas de FFmpeg/FFprobe,
sus versiones y el codificador por hardware detectado. Instala FFmpeg en el
`PATH`, conserva los binarios embebidos junto al ejecutable o ejecuta
`python download_ffmpeg.py` en una copia del código. El código de salida `1`
indica que falta un binario o falló la comprobación del entorno.

## «Archivo no válido o no soportado» con un archivo correcto

Shuttle Codec acepta archivos de hasta **10 GB** que FFmpeg pueda decodificar.
Los archivos vacíos, los que no tienen una extensión multimedia y los que
superan ese límite se rechazan antes de empezar la conversión. Para archivos más
grandes, copia el comando del panel Registro y ejecútalo con FFmpeg directamente.

## La conversión va muy lenta

- Activa la aceleración por hardware si la casilla está disponible; la
  decodificación por hardware (`-hwaccel auto`) también ayuda con fuentes de alta
  resolución.
- Usa un preset más rápido (`ultrafast`/`veryfast`) en lugar de `slow`.
- Evita H.265 en archivos grandes salvo que necesites el tamaño pequeño: en CPU
  es bastante más lento que H.264.
- VP9 en WebM y AV1 por software son intensivos en CPU por diseño. Usa AV1 por
  hardware cuando la cabecera indique un codificador AV1.
- Para pruebas rápidas usa **Recorte** o exporta un solo fotograma en vez de un
  archivo completo.
