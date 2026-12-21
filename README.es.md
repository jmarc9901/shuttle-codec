# Shuttle Codec

**Una GUI moderna, elegante y potente para FFmpeg** — Convierte videos sin escribir un solo comando.

<p align="center">
  <img src="logo.png" alt="Shuttle Codec Logo" width="128"/>
</p>

<p align="center">
  <a href="https://github.com/jmarc9901/shuttle-codec/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg" alt="License">
  </a>
  <a href="https://www.python.org/downloads/">
    <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/jmarc9901/shuttle-codec/ci.yml?branch=main&label=CI" alt="CI">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec">
    <img src="https://img.shields.io/github/stars/jmarc9901/shuttle-codec?style=flat&label=Stars" alt="Stars">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/releases">
    <img src="https://img.shields.io/github/v/release/jmarc9901/shuttle-codec" alt="Release">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/blob/main/CONTRIBUTING.md">
    <img src="https://img.shields.io/badge/contributions-welcome-brightgreen" alt="Contributions">
  </a>
  <a href="https://github.com/jmarc9901/shuttle-codec/actions/workflows/codeql.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/jmarc9901/shuttle-codec/codeql.yml?branch=main&label=CodeQL" alt="CodeQL">
  </a>
</p>

<p align="center">
  <a href="README.md">🇬🇧 English</a>
</p>

> Convierte cualquier archivo de video, audio o imagen con solo arrastrar y soltar. Soporta lote, aceleracion por hardware NVENC/AMF/QSV (con fallback automatico a CPU), salida AV1/ProRes/Opus, recorte de video, conversion a GIF, conversion de imagenes y extraccion de fotogramas, compresion a tamano objetivo, extraccion de audio, faststart para web, normalizacion de volumen, limpieza de metadatos y una **CLI completa**. Tema oscuro estilo Catppuccin Mocha. Interfaz adaptable a cualquier tamano de pantalla.

---

## Capturas y demo

<p align="center">
  <img src="screenshot.png" alt="Ventana principal de Shuttle Codec" width="800"/>
  <br/>
  <em>Modo simple con vista previa, info del archivo, presets y estimación de tamaño</em>
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Shuttle Codec demo" width="800"/>
  <br/>
  <em>Modo simple → Presets → Modo experto → Cambio de idioma</em>
</p>

---

## Caracteristicas principales

### Faciles de usar
- **Modo Simple/Experto**: Por defecto modo simple (solo formato), toggle para opciones avanzadas
- **Arrastra y suelta**: Soporta multiples archivos a la vez
- **Atajos de teclado**: Ctrl+O (abrir), Ctrl+E (convertir), Ctrl+Q (salir), Delete (quitar)
- **Deteccion automatica**: Al cargar un video analiza codec, resolucion y sugiere la configuracion optima
- **Vista previa**: una miniatura del video cargado aparece en el panel de informacion
- **Panel de informacion**: codecs, resolucion, FPS, formato de audio, tamano y duracion visibles siempre
- **Responsive**: La interfaz se adapta a cualquier tamano de ventana con scroll automatico
- **🌐 Internacionalizacion**: Interfaz en Español e Ingles, seleccionable desde la cabecera

### Potentes
- **Conversion de video**: MP4 (H.264/H.265/**AV1**), MKV (H.264/H.265), AVI, MOV (H.264/**ProRes**), WebM (VP9/**AV1**), **GIF**
- **Conversion de audio**: MP3, AAC, WAV, FLAC, OGG, M4A, WMA, **Opus**, **ALAC**, **AIFF**, **AC3**
- **Extraer audio**: saca la pista de audio de cualquier video (MP3, AAC, Opus, FLAC, …)
- **Conversion de imagenes**: PNG, JPG, WebP, BMP, TIFF con calidad y reescalado Lanczos
- **Exportar fotograma**: guarda un fotograma del video como imagen en cualquier instante
- **Tamano objetivo**: «comprime esto a 25 MB» — el bitrate se calcula solo
- **Procesamiento por lotes**: convierte multiples archivos con la misma configuracion; elige carpeta de salida y nunca sobrescribe un archivo (se generan nombres unicos)
- **CLI sin interfaz**: automatiza cualquier conversion, consulta archivos en JSON, lista formatos/presets y diagnostica el entorno sin Qt ni pantalla
- **MP4 listo para web**: `+faststart` mueve el indice al inicio para que el navegador empiece a reproducir antes de terminar la descarga
- **Privacidad**: elimina metadatos y capitulos del contenedor con una casilla
- **Normalizacion de volumen**: EBU R128 (`-16 LUFS`) para un volumen consistente
- **Copia de video**: cambia el contenedor sin recodificar, al instante y sin perdida
- **Conversion a GIF**: genera GIFs optimizados con paleta (palettegen + paletteuse)
- **Recorte de video**: selecciona inicio y fin para recortar segmentos especificos
- **Aceleracion por hardware**: detecta NVENC (NVIDIA), AMF (AMD) o QSV (Intel), admite **AV1 por hardware** cuando esta disponible y **reintenta en la CPU automaticamente** si el encoder de la GPU falla
- **Decodificacion por hardware**: decodificacion opcional en GPU para codecs compatibles
- **Apagar al terminar**: lotes desatendidos, con cuenta atras de 60 s cancelable
- **Control fino**: CRF, preset de codificacion, resolucion, FPS, codec y bitrate de audio, frecuencia de muestreo, canales y mas

### Informativas
- **ETA y velocidad**: tiempo restante estimado y velocidad durante la conversion
- **Info del archivo**: codecs, resolucion, FPS, formato de audio, bitrate y duracion al cargar
- **Estimacion de tamano**: pronostico `≈ MB` que sigue tus ajustes
- **Errores utiles**: al fallar se muestran las ultimas lineas de FFmpeg, no un mensaje generico
- **Abrir carpeta de salida**: accede al resultado tras una conversion individual o un lote
- **Persistencia**: recuerda tamano/posicion de ventana, idioma, ultimos ajustes, carpeta de salida y la cola de lote
- **Log detallado**: registro completo de todas las operaciones, incluido el comando exacto de FFmpeg
- **Reporte de errores en un clic**: el boton 🐞 abre una incidencia en GitHub ya rellena con el diagnostico

---

## Tecnologias

| Capa | Tecnologia |
|------|-----------|
| Lenguaje | Python 3.10+ |
| GUI | PyQt5 |
| CLI | argparse (sin Qt, automatizable) |
| Motor de video | FFmpeg (embebido) |
| Empaquetado | PyInstaller |
| Tema | Catppuccin Mocha |
| Testing | pytest, unittest.mock + conversiones reales de FFmpeg |

---

## Inicio rapido

### Opcion 1: Descargar (Recomendado)
1. Ve a la [ultima version](https://github.com/jmarc9901/shuttle-codec/releases/latest)
2. Descarga el instalador (`shuttle-codec-<version>-setup.exe`) o el
   `shuttle-codec.exe` portable
3. Ejecutalo — FFmpeg ya viene incluido

Cada release publica `SHA256SUMS.txt` para que puedas verificar la descarga.

### Opcion 2: Desde codigo fuente

```bash
# Clonar repositorio
git clone https://github.com/jmarc9901/shuttle-codec.git
cd shuttle-codec

# Instalar dependencias
pip install -r requirements.txt

# Descargar FFmpeg (solo primera vez)
python download_ffmpeg.py

# Ejecutar la GUI
python -m src.main

# O usa la CLI sin interfaz (no necesita Qt ni pantalla)
python -m src.cli --version
python -m src.cli convert clip.mp4 --preset youtube_1080p
python -m src.cli probe clip.mp4 --json
```

Tras `pip install -e .`, los mismos comandos estan disponibles como `shuttle-codec`:

```bash
shuttle-codec convert clip.mp4 --format av1 --resolution 1080p -d out/
shuttle-codec convert *.mov --preset web_720p -j 4
shuttle-codec formats
shuttle-codec doctor
```

Consulta la [referencia de la CLI](docs/CLI.es.md) para todas las opciones.

### Compilar ejecutable

```bash
python download_ffmpeg.py
pip install -e ".[build]"   # pyinstaller + pillow
python build_exe.py
```

El ejecutable estara en `dist/shuttle-codec.exe`.

Tambien puedes generar un instalador de Windows con
[Inno Setup](https://jrsoftware.org/isinfo.php):

```bash
iscc installer/shuttle-codec.iss /DMyAppVersion=2.0.0
```

---

## Documentacion

| Documento | Contenido |
|-----------|-----------|
| [Guia de usuario](docs/USER_GUIDE.es.md) ([en](docs/USER_GUIDE.md)) | Todas las funciones, paso a paso |
| [Referencia de la CLI](docs/CLI.es.md) ([en](docs/CLI.md)) | Conversiones sin interfaz, JSON y recetas de automatizacion |
| [Problemas y FAQ](docs/TROUBLESHOOTING.es.md) ([en](docs/TROUBLESHOOTING.md)) | Problemas habituales, formatos, privacidad |
| [Arquitectura](docs/ARCHITECTURE.md) | Mapa de modulos, hilos, invariantes y como extenderlo |
| [Analisis de mercado](docs/MARKET_ANALYSIS.md) | Competencia y hoja de ruta del producto (en español) |
| [Releasing](docs/RELEASING.md) | Proceso de release, firma de codigo, pin de FFmpeg |
| [Avisos de terceros](THIRD_PARTY_NOTICES.md) | Licencias de FFmpeg/Qt y que debe incluir un release |
| [CHANGELOG](CHANGELOG.md) | Historial de versiones |

---

## Novedades de la v2.0.0

> La v2.0.0 es la **edicion competitiva**: la misma GUI de un clic, ahora con una
> CLI completa, codecs modernos, controles web/streaming y de privacidad, un
> motor mas robusto y una suite de pruebas mucho mas profunda.

### ✨ Añadido
- **CLI sin interfaz** (`shuttle-codec` o `python -m src.cli`): convierte uno o
  varios archivos, `--preset`, `--format`, `--dry-run`, lotes en paralelo con
  `-j`, `probe --json`, `formats`, `presets`, `doctor` y `--lang en|es`. No
  importa Qt, asi que funciona en servidores y CI sin pantalla.
- **Salida AV1**: MP4 y WebM con SVT-AV1, con codificacion AV1 por hardware
  (NVENC/AMF/QSV) cuando esta disponible y fallback automatico a CPU.
- **Apple ProRes 422 HQ** en MOV para edicion y masterizacion.
- **Nuevos formatos de audio**: Opus, ALAC, AIFF y AC3, ademas de **MKV (H.265)**.
- **MP4/MOV listos para web**: `+faststart` activado por defecto en los presets
  MP4 y disponible como casilla y opcion de CLI.
- **Privacidad**: eliminacion opcional de metadatos/capitulos
  (`-map_metadata -1`) en todos los modos.
- **Normalizacion de volumen**: EBU R128 `-16 LUFS` para video y audio.
- **Copia de video**: cambia el contenedor sin recodificar; la copia de audio
  sigue siendo consciente del contenedor.
- **Decodificacion por hardware**: `-hwaccel auto` opcional para codecs
  compatibles.
- **Controles de audio**: codec, bitrate, frecuencia de muestreo y mono/estereo
  en video, audio y extraccion.
- **Miniatura en vivo** del video cargado en el panel de informacion.
- **Carpeta de salida para lotes** con nombres sin colisiones y boton **Abrir
  carpeta de salida** tras conversiones individuales o por lote.
- **Nuevos presets**: TikTok y Web 720p (10 presets en total).

### ⚡ Mejorado
- **Progreso legible por maquina**: FFmpeg `-progress pipe:1` por stdout, con el
  antiguo parser `time=` de stderr como respaldo. Porcentajes monotonos, ETA
  limitada y ningun 100 % falso al fallar.
- **Mejores mensajes de error**: se conservan las ultimas lineas de stderr de
  FFmpeg y la GUI/CLI muestra las cuatro finales en lugar de un error generico.
- **Estimaciones mas precisas**: modelos de bits por pixel para AV1/ProRes,
  estimacion por tamano de origen al copiar video y sin escalado CRF en ProRes.
- **Resumen de archivo mas rico**: FPS y frecuencia/canales de audio visibles en
  el panel y en `shuttle-codec probe`.

### 🐛 Corregido
- **Dialogo ilegible al terminar**: dialogos, tooltips y menus siguen el tema
  oscuro mediante stylesheet y paleta de la aplicacion.
- **La calidad AMF se ignoraba**: `h264_amf`/`hevc_amf` aplican ya el CRF con
  `-rc cqp -qp_i/-qp_p`.
- **Comando de fallback** reescrito en su sitio, sin opciones despues de la ruta
  de salida.

### 🚀 Distribucion y calidad
- **338 tests** con minimo de cobertura del 80 %; `ruff` limpio en todo el arbol
  (con reglas de seguridad), `mypy --strict` limpio en `src/`, CodeQL, `pip-audit`
  semanal y Dependabot.
- **Tests de integracion con FFmpeg real** para el motor de la GUI y la CLI, que
  se omiten si no hay binario usable.
- Instalador de Windows, zip de macOS y AppImage de Linux (best effort), con
  checksums SHA-256 y procedencia SLSA.

### 📚 Documentacion
- Nueva [referencia de la CLI](docs/CLI.es.md) y [analisis de
  mercado](docs/MARKET_ANALYSIS.md), con guia de usuario, FAQ y arquitectura
  actualizadas en ingles y español.

> Versiones anteriores: consulta [CHANGELOG.md](CHANGELOG.md).

---

## Desarrollo

```bash
pip install -e ".[dev]"

python -m pytest tests/ -v                          # 338 tests
python -m pytest tests/ --cov=src --cov-report=term # cobertura (minimo: 80%)
ruff check .                                        # lint (con reglas de seguridad)
mypy src/                                           # tipado estricto
```

Instala los hooks para que los mismos chequeos corran antes de cada commit:

```bash
pip install pre-commit && pre-commit install
```

`tests/test_ffmpeg_integration.py` ejecuta conversiones reales sobre clips
sinteticos y se omite cuando no hay FFmpeg, asi la suite pasa en cualquier sitio.

---

## Estructura del proyecto

```
shuttle-codec/
├── src/
│   ├── __init__.py
│   ├── main.py               # Punto de entrada de la GUI
│   ├── cli.py                # CLI sin interfaz (sin Qt)
│   ├── app.py                # Ventana principal (PyQt5) + orquestacion
│   ├── workers.py            # Worker QThread + gestor de lote
│   ├── ffmpeg_handler.py     # Construccion/ejecucion de comandos FFmpeg
│   ├── ffmpeg_downloader.py  # Busqueda de binarios (embebidos vs sistema)
│   ├── presets.py            # Presets por caso de uso + mapa de resoluciones
│   ├── theme.py              # Paleta y stylesheet Catppuccin Mocha
│   ├── utils.py              # Icono y helpers de tiempo/tamano
│   ├── diagnostics.py        # Texto de diagnostico y URL de incidencia
│   └── i18n.py               # Traducciones ES/EN
├── tests/
│   ├── test_app_smoke.py        # UI headless (se omite sin Qt)
│   ├── test_cli.py              # parsing, dry-run, JSON y ejecuciones reales
│   ├── test_engine_features.py  # codecs, flags, progreso, miniaturas
│   ├── test_ffmpeg_handler.py   # comandos, formatos, hardware, recorte, audio, imagenes
│   ├── test_ffmpeg_integration.py # conversiones reales (se omite sin FFmpeg)
│   ├── test_project_consistency.py # version, traducciones, enlaces de docs
│   ├── test_ffmpeg_downloader.py
│   ├── test_download_ffmpeg.py  # seguridad e integridad de la extraccion
│   ├── test_diagnostics.py      # composicion del informe
│   ├── test_workers.py          # gestor de lote y fallback a CPU
│   ├── test_presets.py
│   ├── test_theme.py
│   ├── test_utils.py
│   └── test_i18n.py
├── installer/               # Script de Inno Setup (instalador Windows)
├── docs/                    # Guia de usuario, CLI, FAQ, arquitectura, analisis de mercado
├── resources/bin/           # Binarios FFmpeg embebidos
├── download_ffmpeg.py       # Descarga FFmpeg desde GitHub
├── build_exe.py             # Build con PyInstaller
├── pyproject.toml
└── requirements.txt
```

---

## Licencia

Apache 2.0 — Con atribucion y proteccion de patentes.

---

<p align="center">
  <b>Shuttle Codec</b> — Hecho por <a href="https://github.com/jmarc9901">@jmarc9901</a>
</p>
