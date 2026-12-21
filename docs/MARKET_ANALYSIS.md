# Shuttle Codec — Análisis competitivo y hoja de ruta

> Documento de producto para la edición **v2.0.0** (diciembre de 2026).
> El objetivo no es describir la competencia con datos de mercado en tiempo real,
> sino fijar una posición de producto defendible y decidir qué construir después.

---

## 1. Resumen ejecutivo

Shuttle Codec compite en un mercado maduro y muy poblado: conversores de vídeo
de escritorio con FFmpeg por debajo. Los líderes gratuitos (HandBrake, Shutter
Encoder, las distintas GUI de FFmpeg) ganan en potencia y comunidad; los
productos de pago (Movavi, WinX, Adobe Media Encoder) ganan en marketing,
tutoriales y flujos guiados.

La v2.0.0 no intenta ser «otro HandBrake». Su posición es:

> **La forma más rápida de convertir bien sin saber qué es un CRF:** presets
> claros, valores seguros por defecto, automatización real (CLI) y controles
> avanzados solo cuando se piden.

Esa combinación —simplicidad de producto de pago + potencia y transparencia de
FFmpeg + automatización sin Qt— es el hueco competitivo que explota la edición
v2.0.0.

---

## 2. Mapa de competidores

| Producto | Modelo | Fortalezas | Debilidades que Shuttle Codec puede explotar |
|----------|--------|------------|-----------------------------------------------|
| **HandBrake** | Gratis, open source | Referencia del sector, presets de dispositivos, cola, filtros, comunidad enorme | Interfaz densa para quien solo quiere convertir; poca orientación «elige tu destino»; CLI aparte (`HandBrakeCLI`) con curva propia; sin flujo integrado de imagen/fotograma |
| **Shutter Encoder** | Gratis (donaciones), Java | Catálogo enorme de funciones, edición, subtítulos, imágenes, audio | Interfaz sobrecargada de opciones; dependencia de Java; experiencia visual menos cuidada; no está pensado para «una sola decisión» |
| **FFmpeg + GUI genéricas** | Gratis | Potencia total, actualizaciones rápidas | Cada GUI tiene su propio modelo mental; muchas abandonadas; errores de FFmpeg sin traducir; instalación de FFmpeg a cargo del usuario |
| **Movavi Video Converter** | Pago | Marketing, presets, experiencia muy guiada, soporte | Precio, telemetría/upgrade prompts, funciones bloqueadas; menor transparencia sobre el comando real |
| **WinX HD Video Converter** | Pago | Marca, descargas/YouTube, perfiles de dispositivo | Interfaz anticuada, límites de prueba, sensación de bloatware |
| **Adobe Media Encoder** | Suscripción | Integración Creative Cloud, códecs profesionales, render farms | Precio y peso; sobra para el 90 % de las conversiones cotidianas |
| **Conversores online** | Freemium | Cero instalación | Privacidad, límites de tamaño, colas, dependencia de red |

### Lo que el usuario compara de verdad

1. **¿Me deja elegir el destino o tengo que entender códecs?**
2. **¿Funciona a la primera con mi archivo?**
3. **¿Puedo convertir muchos archivos sin vigilar?**
4. **¿Me dice cuánto va a pesar y cuánto falta?**
5. **¿Puedo automatizarlo o integrarlo en mi flujo?**
6. **¿Es gratis, sin cuentas ni subidas a la nube?**

Shuttle Codec responde «sí» a las seis. La mayoría de competidores responde
«sí» a cuatro o cinco.

---

## 3. Posicionamiento de Shuttle Codec v2.0.0

### Propuesta de valor

- **Simple por defecto, experto a un clic.** Modo simple con presets de destino;
  modo experto con CRF, resolución, FPS, audio, metadatos, hardware y más.
- **Códecs modernos sin fricción.** H.264/H.265, **AV1**, **ProRes**, VP9, GIF;
  audio **Opus/ALAC/AIFF/AC3**, además de los formatos habituales.
- **Listo para publicar.** `+faststart` por defecto en MP4, normalización de
  volumen EBU R128 y limpieza de metadatos.
- **Automatización de verdad.** CLI sin Qt, `probe --json`, `formats`, `presets`,
  `doctor`, lotes en paralelo y `--dry-run`.
- **Privacidad por diseño.** Todo ocurre en local; no hay cuentas, telemetría ni
  subida de archivos.
- **Errores útiles.** Se muestran las últimas líneas de FFmpeg y se ofrece un
  informe de bug con diagnóstico, no un «ha fallado» genérico.

### Público objetivo (en orden)

1. **Creadores de contenido** que publican en YouTube/TikTok/WhatsApp y quieren
   un preset que funcione.
2. **Usuarios técnicos ligeros** (soporte, docencia, marketing) que necesitan
   lotes y resultados reproducibles sin escribir scripts de FFmpeg.
3. **Automatizadores** que quieren una CLI fiable con JSON y código de salida
   claro, sin montar su propio wrapper.
4. **Equipos pequeños** que valoran privacidad y coste cero frente a la nube.

### Lo que Shuttle Codec no es (todavía)

- No es un editor de vídeo (no hay timeline, subtítulos, filtros creativos).
- No es un descargador de plataformas ni un conversor online.
- No es un sustituto de DaVinci/Adobe para postproducción profesional.
- No es (aún) una herramienta de render distribuido.

Definir estos límites evita competir en todos los frentes y mantiene el foco.

---

## 4. Análisis DAFO

### Fortalezas

- Interfaz limpia y coherente (Catppuccin Mocha), con modo simple/experto real.
- Motor FFmpeg completo y **transparente**: el comando exacto queda en el log.
- Presets de destino bien elegidos (YouTube, TikTok, WhatsApp, Telegram,
  Discord, web, GIF, alta calidad, tamaño pequeño).
- CLI integrada, no un añadido: comparte motor, presets y formatos con la GUI.
- Fallback automático de hardware a CPU: menos fallos inexplicables.
- Empaquetado cuidado: instalador Windows, macOS, AppImage, checksums,
  procedencia SLSA, FFmpeg embebido.
- Calidad interna: 338 tests, `ruff`, `mypy --strict`, CodeQL, integración real.

### Debilidades

- Marca y comunidad mucho menores que HandBrake o Shutter Encoder.
- Sin edición, subtítulos, filtros avanzados ni timeline.
- Sin versión móvil ni web.
- Documentación y tutoriales aún jóvenes comparados con los líderes.
- Rendimiento en AV1 por software puede ser lento en equipos sin GPU AV1.

### Oportunidades

- Cansancio de suscripciones y de conversores online con límites/privacidad.
- AV1 empieza a ser demandado por creadores y plataformas.
- Hueco entre «CLI de FFmpeg» y «GUI de pago»: automatización con buena UX.
- Comunidad hispanohablante poco atendida por las GUI dominantes.
- Integraciones ligeras: explorador de archivos, «Enviar a», recetas de CI.

### Amenazas

- HandBrake puede copiar cualquier función aislada (presets, AV1) y tiene más
  alcance.
- Guiños de plataformas (YouTube/TikTok) cambian requisitos y códecs.
- Fragmentación de códecs y contenedores; drivers de hardware inconsistentes.
- Productos de pago con marketing agresivo pueden ocupar la búsqueda genérica.
- Fatiga de herramientas: el usuario puede quedarse con «lo que ya conoce».

---

## 5. Comparativa funcional (v2.0.0)

| Capacidad | Shuttle Codec | HandBrake | Shutter Encoder | GUI FFmpeg típica | Pago (Movavi/WinX) |
|-----------|:-------------:|:---------:|:---------------:|:-----------------:|:------------------:|
| Presets por destino | ✅ | ✅ | ✅ | ⚠️ variable | ✅ |
| Modo simple / experto | ✅ | ❌ | ⚠️ | ❌ | ✅ |
| AV1 (MP4/WebM) | ✅ | ✅ | ✅ | ⚠️ | ⚠️ |
| ProRes | ✅ | ❌ | ✅ | ⚠️ | ⚠️ |
| Opus / ALAC / AIFF / AC3 | ✅ | ⚠️ | ✅ | ⚠️ | ⚠️ |
| Faststart por defecto | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| Normalización de volumen | ✅ | ⚠️ | ✅ | ⚠️ | ✅ |
| Limpieza de metadatos | ✅ | ✅ | ✅ | ⚠️ | ⚠️ |
| Copia de vídeo (remux) | ✅ | ✅ | ✅ | ✅ | ⚠️ |
| CLI integrada y documentada | ✅ | ✅ (aparte) | ✅ | ⚠️ | ❌ |
| Salida JSON (`probe/formats`) | ✅ | ❌ | ❌ | ❌ | ❌ |
| Diagnóstico (`doctor`) | ✅ | ❌ | ❌ | ❌ | ❌ |
| Sin Java / sin cuenta | ✅ | ✅ | ❌ Java | ✅ | ✅ |
| Precio | Gratis | Gratis | Gratis | Gratis | Pago |
| Privacidad local | ✅ | ✅ | ✅ | ✅ | ⚠️ |

Leyenda: ✅ sí, ⚠️ parcial o depende de la versión, ❌ no.

---

## 6. Decisiones de producto que explica la v2.0.0

1. **Presets antes que ajustes.** El usuario elige «YouTube 1080p» o «TikTok»,
   no un códec. Los controles finos siguen disponibles, pero no son la entrada.
2. **La CLI es ciudadana de primera clase.** Misma validación, mismos presets y
   mismos formatos que la GUI; `--dry-run` y JSON para integrarse.
3. **Valores seguros por defecto.** Faststart en MP4, AAC para audio de vídeo,
   fallback a CPU, nombres de salida sin colisiones.
4. **Transparencia.** El comando de FFmpeg se registra; los errores muestran las
   últimas líneas reales; no se oculta la complejidad, se pospone.
5. **Privacidad como función.** Sin red en tiempo de ejecución, sin cuentas, con
   eliminación de metadatos a un clic.
6. **Calidad de ingeniería como ventaja de confianza.** Tests, tipado estricto,
   lint, integración real y releases reproducibles.

---

## 7. Hoja de ruta

### Corto plazo (v2.1): pulir la conversión diaria

- **Perfiles de salida guardables** («mi preset de TikTok») con nombre propio.
- **Arrastrar una carpeta** para encolar todo su contenido.
- **Estimación antes de convertir** también para lotes (total y por archivo).
- **Historial de conversiones** con «abrir carpeta» y «repetir con otros ajustes».
- **Mensajes traducidos** para los errores de FFmpeg más frecuentes.
- **Progreso en la barra de tareas** (Windows) y notificación al terminar.

### Medio plazo (v2.2): flujos y edición ligera

- **Recorte visual** con vista previa y fotogramas clave.
- **Miniaturas y capítulos** (extraer, insertar, borrar).
- **Subtítulos**: incrustar `.srt`/`.ass`, quemar o conservar como pista.
- **Rotar/voltear y recortar encuadre** (crop) sin salir de la app.
- **Comparador A/B** de ajustes (tamaño/calidad) antes de lanzar el lote.
- **Recetas CLI** descargables para YouTube/TikTok/web.

### Largo plazo (v3): plataforma

- **Cola persistente con reanudación** tras cerrar la aplicación.
- **Render distribuido** opcional en red local (un coordinador, varios nodos).
- **Perfiles de equipo** compartidos (JSON versionado).
- **Plugins/extensiones** para presets y validaciones propias.
- **Versión web local** (servidor en la máquina del usuario) para acceso desde
  el navegador sin subir archivos a terceros.
- **Firma de código completa** en Windows/macOS y canal de actualización.

Prioridad recomendada: primero **fiabilidad y flujos** (v2.1), después
**edición ligera** (v2.2) y solo entonces **plataforma** (v3). Añadir funciones
de edición antes de pulir la conversión diluye la propuesta.

---

## 8. Métricas para saber si funciona

- **Activación**: porcentaje de instalaciones que completan una conversión en la
  primera sesión.
- **Éxito a la primera**: conversiones correctas / intentos, por formato.
- **Uso de presets vs experto**: si el 80 % usa presets, la simplicidad funciona.
- **Lotes**: archivos por lote y uso de `-j` en CLI.
- **Retención**: usuarios que vuelven a convertir en 30 días.
- **Errores**: tasa de fallo por codec/contenedor y causas principales.
- **Soporte**: incidencias por cada 1.000 conversiones y tiempo de resolución.
- **CLI**: instalaciones que usan `probe --json`/`doctor` (señal de integración).

Sin telemetría, estas métricas se obtienen de issues, encuestas y pruebas
voluntarias; la privacidad sigue siendo un valor del producto.

---

## 9. Conclusión

La v2.0.0 convierte a Shuttle Codec en una alternativa creíble para quien quiere
**resultados correctos sin estudiar FFmpeg**, y en una herramienta seria para
quien quiere **automatizar sin renunciar a una buena interfaz**. No necesita
ganar a HandBrake en número de filtros: necesita ganar en claridad, confianza y
flujo de trabajo. La hoja de ruta propuesta protege ese foco.

---

Documentos relacionados: [README](../README.md) ·
[Guía de usuario](USER_GUIDE.es.md) · [CLI](CLI.es.md) ·
[Arquitectura](ARCHITECTURE.md).
