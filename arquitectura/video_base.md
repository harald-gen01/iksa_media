# Video base ensamblado

Después de `READY_FOR_EDIT`, Video Assembler arma, por encargo del Coordinador
de Postproducción, un MP4 con la narración y los visuales
ya producidos. Es trabajo local con el FFmpeg del ambiente: no llama a modelos ni
consume APIs, salvo cuando se pide música generada. `produccion producir` lo hace
al terminar; también puede pedirse por separado:

```sh
uv run produccion video ensamblar --ruta /RUTA/ABSOLUTA/DEL/VIDEO
uv run produccion video ensamblar --ruta /RUTA/ABSOLUTA/DEL/VIDEO --musica lyria
```

Salida, en `video_final/`:

- `video_base_vNNN.mp4`: 1920×1080 a 30 cuadros por segundo, voz y visuales, sin
  música. Incluye capítulos internos, uno por escena musical.
- `escenas_vNNN.md`: inicio y fin de cada escena, su atmósfera y el nombre del
  archivo de pista que le corresponde, además de la tabla de cortes.
- `video_musica_vNNN.mp4`: solo con `--musica propia` o `--musica lyria` y al
  menos una pista; véase «Música». El video base se entrega siempre.

El manifiesto de cada video queda en `10_manifiestos/` con los hashes de sus
entradas. Repetir el comando sin cambios no vuelve a renderizar.

## Reglas de imagen

Cada corte de audio muestra el visual que el plan le asigna, durante exactamente
la duración de ese corte. Los cambios entre visuales son por corte directo.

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
`video ensamblar`; sin la opción se usa el de `produccion configurar`, que por
defecto es `ninguna`.

| Modo | Qué hace |
| :--- | :--- |
| `ninguna` | Entrega solo el video base. Si hay pistas colocadas, avisa cómo mezclarlas. |
| `propia` | Mezcla las pistas que el usuario guardó en `07_musica/escena_NNN_pista.mp3`. Sus derechos y licencias son responsabilidad del usuario. |
| `lyria` | Music Track Producer genera una pista instrumental por cada escena sin archivo y después se mezclan todas. |

### Pistas generadas

El Coordinador Musical identifica las escenas sin pista, se las encarga una por
una a Music Track Producer y verifica que cada archivo coincida con su recibo.
Music Track Producer arma la solicitud con lo que la escena pide en la guía de
Music Producer. Abre con el estado de ánimo y el género que la guía declaró para
esa escena, sigue con sus términos de búsqueda, tempo, instrumentación, atmósfera,
energía y lo que debe evitarse. El ánimo lo dicta cada escena: no hay un tono
fijo. Pide 15 segundos más que la duración de la escena, entre 30 y 195, porque
el proveedor respeta la duración solo de forma aproximada. Siempre pide música
instrumental, sin voz, letra ni coros. Usa `lyria-3.5` con
`GEMINI_API_KEY`; `GEMINI_MODEL_MUSIC` en `.env_modelos` sustituye el modelo.

- Cada pista reserva una unidad de `music_tracks` de la política de consumo antes
  de pedirse y deja un recibo en `10_manifiestos/pista_escena_NNN_<hash>.json` con
  solicitud, modelo, duración medida y hash.
- Una pista que ya existe nunca se regenera. Para pedir otra versión de una
  escena se borra su archivo y se repite el comando; cada versión se cobra.
- Si una escena no obtiene pista, el aviso `musica` nombra la escena y el motivo
  (`BUDGET_EXHAUSTED`, `POLICY_REQUIRED` o el código del proveedor: `lyria_sin_audio_<estado>`,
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
`pistas/<hash>.mp3` junto a `pistas/<hash>.json`, que guarda solicitud, modelo,
duraciones, criterio de la escena, proyecto, escena y fecha. La carpeta vive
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

Subtítulos (los genera YouTube), segmentos a cámara de intro y salida, y la
selección de música aportada. Los valores de zoom, desvanecimiento y distancia bajo la voz
son constantes de `src/produccion/domain/video_assembly.py`.
