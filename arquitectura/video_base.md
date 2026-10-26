# Video base ensamblado

Después de `READY_FOR_EDIT`, Video Assembler arma, por encargo del Coordinador
de Postproducción, el video de YouTube de principio a fin: apertura de marca,
intro del conductor, el contenido con la narración y los visuales ya producidos,
outro y cierre de marca, más la portada para subir a YouTube. El armado es local
con el FFmpeg del ambiente; solo consumen APIs la voz y la imagen del conductor, su
portada y la música generada.
`produccion producir` lo hace al terminar; también puede pedirse por separado:

```sh
uv run produccion video ensamblar --ruta /RUTA/ABSOLUTA/DEL/VIDEO
uv run produccion video ensamblar --ruta /RUTA/ABSOLUTA/DEL/VIDEO --musica lyria
```

Salida, en `video_final/`, y nada más:

- `video_base_vNNN.mp4`: el video completo, 1920×1080 a 30 cuadros por segundo,
  con la voz del contenido y la del conductor, sin música. Incluye capítulos
  internos, uno por escena musical.
- `video_musica_vNNN.mp4`: el mismo video con la música de Lyria o propia bajo el
  contenido y la música de marca en la apertura y el cierre. Solo con
  `--musica propia` o `--musica lyria` y al menos una pista; véase «Música». El
  video base se entrega siempre.
- `portada_youtube_vNNN.png`: la portada para subir a YouTube, con el rostro del
  conductor; véase «Portada para YouTube».

El contenido solo y su mezcla se arman antes en `10_manifiestos/armado/`
(`contenido_vNNN.mp4`, `contenido_musica_vNNN.mp4`), junto a `escenas_vNNN.md`:
inicio y fin de cada escena del contenido, su atmósfera y el nombre del archivo
de pista que le corresponde, además de la tabla de cortes. Los tiempos de
`escenas_vNNN.md` son los del contenido solo; los capítulos del video completo
ya van recorridos por la apertura.

El manifiesto de cada video queda en `10_manifiestos/` (`video_completo_vNNN.json`
y `video_completo_musica_vNNN.json`) con los hashes de sus entradas. Repetir el
comando sin cambios no vuelve a renderizar ni a pagar. Sin perfil del canal
(`channel_profile` en `.produccion.json`) no hay apertura ni cierre y el comando
entrega solo el contenido. En ejecución simulada no se generan las piezas del
conductor.

## Apertura y cierre

    banner → negro → portada → negro → intro → negro (corte directo) → contenido
    contenido → negro → outro → negro → banner → fundido a negro

- Banner 1 s, acercándose; portada (la miniatura vigente) 2 s, alejándose; cada
  negro 0.7 s, quieto.
- Intro y outro: la imagen del conductor con Ken Burns (acercamiento en el intro,
  alejamiento en el outro) durante 0.5 s de aire, su voz y 0.3 s de aire.
- Todos los difuminados duran 0.5 s y reparten su mitad a cada pieza; los que
  entran y salen del contenido caben dentro de su segundo de aire. Del intro al
  negro el corte es directo.
- El primer capítulo empieza en 0:00, como pide YouTube.

Los archivos fijos de marca y la voz del conductor viven en
`<perfil>.youtube.json`, junto al perfil del canal: `banner`, `opening_background`,
`closing_background`, `intro_music` y `outro_music` con rutas absolutas que deben
existir; `host_voice` (voz, estabilidad, similitud, idioma y formato de
ElevenLabs) y `host_voice_tempo`. Nada de eso está en el código. Un archivo de
marca faltante detiene el armado con un mensaje claro y no toca el video anterior.

### Piezas del conductor

Con el texto de Host Segments Writer, el armado genera en `08_conductor/generado/`:

- `intro_001.mp3` y `outro_001.mp3`: la voz del conductor en ElevenLabs con el
  modelo de `ELEVENLABS_MODEL_HOST` (`.env_modelos`) y la voz del perfil. Reserva
  `elevenlabs_characters` y pasa el control técnico de audio; una toma que falla
  se cobra y se pide otra.
- `intro_001.png` y `outro_001.png`: una imagen 16:9 a partir del `image_prompt`
  del segmento, sin personas, rostros, texto ni cifras. Reserva `images` y la
  revisa Production Reviewer (Gemini); un rechazo genera otra imagen, hasta
  `max_resource_revisions`.

Cada voz, imagen y revisión deja su recibo en `10_manifiestos/` y se reutiliza
mientras su archivo siga intacto. Si falta cuota o un proveedor falla, el aviso
«Apertura y cierre pendientes» lo dice y se entrega el contenido solo. Grabar una
toma propia sigue siendo opcional (`host_video` pendiente en la entrega).

### Portada para YouTube

Hay dos portadas. La miniatura del paquete (`09_empaque_youtube/miniatura_vNNN.png`)
va siempre sin personas y es la que aparece en la apertura del video. La portada que
se sube a YouTube lleva el rostro real del conductor, nunca uno inventado:

- Parte del fondo sin texto de esa miniatura y de la primera foto de `host_photos`
  en `<perfil>.youtube.json` (fotos del conductor con fondo verde, con ruta absoluta
  y gesto; el orden lo decide el usuario). El generador recibe ambas imágenes con
  fidelidad alta para conservar el rostro y cambiar el verde por la escena; el
  texto se compone después, igual que en la miniatura.
- Reserva `images`. Production Reviewer (Gemini) la compara con la foto: rechaza si
  el rostro no coincide, si aparece otra persona, si quedan bordes verdes o si hay
  texto generado. Un rechazo genera otra, hasta `max_resource_revisions`.
- La foto se copia a `08_conductor/generado/foto_conductor_<hash>.<ext>` para que la
  revisión pueda adjuntarla; la portada en revisión vive en
  `08_conductor/generado/portada_youtube.png` y solo la aprobada pasa a `video_final/`.
- Va después de los videos y no los detiene: si falla, el aviso «Portada para YouTube
  pendiente» dice por qué. Cambiar de foto no vuelve a armar los videos.

### Audio de la apertura y el cierre

- La voz del conductor se acelera con `atempo` (sin cambiar el tono) según
  `host_voice_tempo`; el MP3 de ElevenLabs se conserva intacto. Se nivela a la
  sonoridad de la voz del contenido, con un ajuste máximo de ±12 dB.
- Solo en el video con música: la música de entrada suena desde el inicio hasta
  que entra el contenido y sale bajando; la de salida suena desde el primer negro
  del cierre hasta el final, entrando en 1 s y saliendo en 2. Ambas quedan 6 LU
  por debajo de la voz y bajan a 17 LU bajo la voz del conductor, con rampas de
  0.3 s.

## Reglas de imagen

Cada corte de audio muestra el visual que el plan le asigna, durante exactamente
la duración de ese corte. Los cambios entre visuales son por corte directo.
El video deja 1 s de aire al inicio, antes de la voz, y 1 s al final, después del
último corte, para transiciones en la edición. Durante ese aire la imagen queda
quieta, sin voz. Escenas, capítulos y música se recorren ese segundo.

- Visual explicativo o evidencia real: imagen fija, sin movimiento.
- Escena realista: Ken Burns centrado de 12 % a lo largo del corte.
- Una escena que cubre varios cortes empieza con acercamiento y alterna:
  acercamiento, alejamiento, acercamiento.
- Una escena de un solo corte usa el movimiento contrario al de la escena
  anterior, de modo que se alternan a lo largo del video.

La voz se concatena corte por corte ya decodificada. Unir los MP3 por copia añade
relleno en cada frontera y desfasa la imagen respecto de la narración.

## Música

La música se añade después de la entrega y nunca forma parte del paquete
`READY_FOR_EDIT`. El modo se elige con `--musica` en `producir` o en
`video ensamblar`. Al crear el video, el modo vigente (el de `--musica` o el de
`produccion configurar`, que por defecto es `ninguna`) queda guardado en su
`project.json` como `music_mode`. Reanudar o ensamblar sin `--musica` usa ese
modo guardado; un `--musica` nuevo lo reemplaza. Un proyecto sin modo guardado
usa la configuración local.

| Modo | Qué hace |
| :--- | :--- |
| `ninguna` | Entrega solo el video base. Si hay pistas colocadas, avisa cómo mezclarlas. |
| `propia` | Mezcla las pistas que el usuario guardó en `07_musica/escena_NNN_pista.mp3`. Sus derechos y licencias son responsabilidad del usuario. |
| `lyria` | Music Track Producer genera una pista instrumental por cada escena sin archivo y después se mezclan todas. |

### Pistas generadas

El Coordinador Musical identifica las escenas sin pista, se las encarga una por
una a Music Track Producer y verifica que cada archivo coincida con su recibo.
La solicitud a Lyria tiene un esquema exacto, `MusicRequest`
(`src/produccion/domain/music_request.py`). Music Producer entrega en cada escena
el bloque `lyria`, en inglés: de uno a dos géneros y de uno a tres ánimos tomados
de una lista cerrada (`lyria_vocabulary.py`, copiada de las guías oficiales de
prompts de Lyria de AI Studio y Google Cloud), intensidad `low`, `medium` o
`high`, instrumentación, tempo, estilo, atmósfera, energía y lo que se evita. El
ánimo lo dicta cada escena: no hay un tono fijo. Los campos en español, los
términos y los filtros de la guía siguen siendo para la Biblioteca de audio de
YouTube; Lyria no los lee.

El esquema se valida dos veces. Al nacer la guía, una salida que no cumple se
rechaza y se vuelve a pedir a Music Producer, con cobro y dentro del límite de
intentos. Antes de mandar, el Coordinador Musical arma la solicitud con la
duración; si no cumple, la escena no se manda ni consume cuota y se informa como
`solicitud_musical_invalida:<campos>`. Los textos libres que traen letras propias
del español se rechazan; es una detección parcial del idioma.

La plantilla es una sola: género, ánimo con intensidad, instrumentación, tempo,
estilo, atmósfera, energía, lo que se evita, la línea de solo instrumental y la
duración. Pide 15 segundos más que la duración de la escena, entre 30 y 195,
porque el proveedor respeta la duración solo de forma aproximada. Usa el
modelo de `GEMINI_MODEL_MUSIC`, obligatorio en `.env_modelos`, con `GEMINI_API_KEY`;
sin esa línea no se genera música.

- Cada pista reserva una unidad de `music_tracks` de la política de consumo antes
  de pedirse y deja un recibo en `10_manifiestos/pista_escena_NNN_<hash>.json` con
  la solicitud estructurada, el texto enviado, modelo, duración medida y hash.
- Una pista que ya existe nunca se regenera. Para pedir otra versión de una
  escena se borra su archivo y se repite el comando; cada versión se cobra.
- Si una escena no obtiene pista, el aviso `musica` nombra la escena y el motivo
  (`solicitud_musical_invalida:<campos>`, `BUDGET_EXHAUSTED`, `POLICY_REQUIRED`,
  `PROVIDER_LIMIT` o
  el código del proveedor: `lyria_sin_audio_<estado>`,
  `lyria_audio_corrupt`, `lyria_audio_demasiado_corto`, `lyria_audio_no_reproducible`,
  `lyria_error_<clase>` o un `gemini_http_NNN`). Las demás se
  mezclan y el video base sigue disponible.
- Nadie revisa por modelo la calidad musical ni la ausencia de voz: lo escucha y
  decide el usuario. El audio lleva la marca inaudible SynthID del proveedor.
- En ejecución simulada no se genera música.

El manifiesto de la mezcla registra por pista su origen: `aportada` cuando la
colocó el usuario y `generada` cuando su hash coincide con un recibo.

### Biblioteca de audio

Con `produccion configurar --biblioteca /RUTA`, cada pista generada se copia a
`pistas/<hash>.mp3` junto a `pistas/<hash>.json`, que guarda el texto enviado,
la solicitud estructurada, modelo, duraciones, proyecto, escena y fecha. La carpeta vive
fuera del repositorio del motor. La copia es repetible y no incluye pistas
aportadas ni pistas que el usuario sustituyó. El motor todavía no busca en la
biblioteca: reutilizar una pista es copiarla a `07_musica/` y usar `propia`.

### Mezcla

La mezcla tarda segundos porque reutiliza la imagen.

- La pista se repite si es más corta que su escena. Entra subiendo durante 2
  segundos y sale bajando durante 5.
- Entre dos escenas con pista hay fundido cruzado: la que sale se prolonga 2
  segundos dentro de la escena siguiente, mientras la nueva entra.
- Cada pista se nivela por sonoridad: queda 17 LU por debajo de la voz, venga
  grabada fuerte o suave. Nunca se amplifica.
- La voz conserva su nivel. Una escena sin archivo queda sin música.

Cambiar o añadir pistas genera una versión nueva del video con música; el video
base no cambia.

## Fuera de alcance

Subtítulos (los genera YouTube), las tomas a cámara intermedias del conductor y
la selección de música aportada. Los valores de zoom, desvanecimiento y distancia
bajo la voz son constantes de `src/produccion/domain/video_assembly.py`; los de la
apertura y el cierre, de `src/produccion/domain/video_frame.py`.
