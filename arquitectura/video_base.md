# Video base ensamblado

Después de `READY_FOR_EDIT`, el motor arma un MP4 con la narración y los visuales
ya producidos. Es trabajo local con el FFmpeg del ambiente: no llama a modelos ni
consume APIs. `produccion producir` lo hace al terminar; también puede pedirse por
separado:

```sh
uv run produccion video ensamblar --ruta /RUTA/ABSOLUTA/DEL/VIDEO
```

Salida, en `video_final/`:

- `video_base_vNNN.mp4`: 1920×1080 a 30 cuadros por segundo, voz y visuales, sin
  música. Incluye capítulos internos, uno por escena musical.
- `escenas_vNNN.md`: inicio y fin de cada escena, su atmósfera y el nombre del
  archivo de pista que le corresponde, además de la tabla de cortes.
- `video_musica_vNNN.mp4`: solo cuando existen pistas; véase «Música».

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

El motor no descarga ni elige música. El usuario guarda una pista por escena con
el nombre que indica la guía (`07_musica/escena_001_pista.mp3`, …) y vuelve a
ejecutar `video ensamblar`. La mezcla tarda segundos porque reutiliza la imagen.

- La pista se repite si es más corta que su escena. Entra subiendo durante 2
  segundos y sale bajando durante 5.
- Entre dos escenas con pista hay fundido cruzado: la que sale se prolonga 2
  segundos dentro de la escena siguiente, mientras la nueva entra.
- Cada pista se nivela por sonoridad: queda 20 LU por debajo de la voz, venga
  grabada fuerte o suave. Nunca se amplifica.
- La voz conserva su nivel. Una escena sin archivo queda sin música.

Cambiar o añadir pistas genera una versión nueva del video con música; el video
base no cambia.

## Fuera de alcance

Subtítulos (los genera YouTube), segmentos a cámara de intro y salida, y la
selección de música. Los valores de zoom, desvanecimiento y distancia bajo la voz
son constantes de `src/produccion/domain/video_assembly.py`.
