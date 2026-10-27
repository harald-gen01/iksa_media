# Ramas de plataforma

La investigación (Research Brief, fuentes y afirmaciones auditadas) es el tronco
común y se hace una sola vez por tema. De ella nace la rama YouTube, que es el
motor de producción y entrega el video largo en `READY_FOR_EDIT`. Las demás ramas
reutilizan ese material para otra plataforma sin modificarlo.

    Investigación (tronco) ─┬─ rama YouTube   (motor de producción)
                            ├─ rama Facebook  (shorts verticales)
                            └─ otra plataforma (su carpeta en ramas/)

## Comando

```sh
uv run produccion rama facebook --ruta /RUTA/ABSOLUTA/DEL/VIDEO \
  --perfil /RUTA/ABSOLUTA/DEL/PERFIL/canal.json [--youtube https://...]
```

- Si la rama YouTube del video no está en `READY_FOR_EDIT`, el comando se niega y
  no crea nada.
- Recorre abrir → guion → voz → visuales → armado → portadas → entrega. Cada paso
  reutiliza sus recibos y archivos vigentes, así que repetir el comando no vuelve a
  pagar nada y reanudar después de un bloqueo continúa donde se quedó.
- `--youtube` guarda en `rama.json` el link del video completo; las corridas
  siguientes lo usan sin repetirlo. Solo la entrega lo agrega al post, antes de
  los hashtags. El post no lleva fuentes: van en pantalla en el video.
- Solo hay ejecución real. Un bloqueo sale con código 2, su código (por ejemplo
  `BUDGET_EXHAUSTED`, `MUSIC_MISSING` o `DELIVERY_MODIFIED`) y el comando para
  reanudar. Un error de datos o de configuración sale con código 1.

## Salida

Todo vive en `<video>/ramas/<plataforma>/`; la rama nunca escribe en
`project.json` ni en las carpetas de YouTube.

- `rama.json`: plataforma y perfil vigentes con su hash, política y libro de
  consumo propios, artefactos con hash y el link de YouTube.
- `guion/`, `voz/`, `visuales/`, `cuadros/`, `video/`, `portadas/` y `recibos/`: trabajo
  intermedio.
- `READY_FOR_EDIT/short_NN/` con `short.mp4`, `portada.jpg`, `guion.txt` y
  `post.txt`, más `inventario.json` con los hashes. Se arma en un temporal y se publica por
  renombrado. Si cambia algo (otros shorts o un link nuevo), la entrega anterior
  íntegra pasa completa a `entregas/vNNN/`. Si alguien modificó la entrega
  publicada, la rama se detiene con `DELIVERY_MODIFIED` y no la toca.

## Shorts de Facebook

- Hasta 3 shorts por video. Bloques hook, dato 1, dato 2, por qué importa y
  pregunta. Cada cifra en pantalla sale de la investigación con su fuente. Guion de
  OpenAI, revisión de Gemini y reglas deterministas del motor.
- Voz con ElevenLabs (un MP3 por bloque, revisado por el inspector técnico del motor).
  El armado la acelera sin cambiar el tono según `voice_tempo` del perfil de la rama
  (1.0 la deja tal cual); los MP3 se conservan intactos y los tiempos se miden sobre
  la voz acelerada.
- Visuales nativos 1080×1920. Las gráficas y tarjetas se redibujan desde la receta
  verificada del plan visual, sobre el fondo de marca. Las escenas se generan en
  vertical con el prompt de YouTube y Gemini las revisa.
- El armado es estático, con difuminados entre imágenes. Abre con la portada y el
  logo sonoro de marca; la música es la pista de YouTube de la escena del primer
  dato, bajo la voz.
- Portada por short (`portada.jpg`, 1080×1920, JPEG sRGB como pide Meta para la
  portada de un Reel). `cover_producer` (OpenAI) escribe la frase, de 3 líneas y 5
  palabras como máximo, que nombra al protagonista del short, y el prompt del fondo. El fondo se genera sin personas,
  rostros, texto ni números; se permiten flechas y velas decorativas sin cifras. El
  motor escribe la frase en Impact, blanca con contorno negro y la última línea en
  amarillo, dentro del cuadrado central que Meta conserva al compartir al feed.
  `cover_reviewer` (Gemini) revisa la portada compuesta: un rechazo del fondo pide
  otra imagen y uno de la frase la regresa al productor. Tres rechazos detienen
  con `COVER_REVIEW_LIMIT`.
- Los tiempos, niveles y medidas viven en `ramas/facebook/formato.json`.

## Agregar una plataforma

1. Crear `ramas/<plataforma>/` con `reglas.md` (lo que leen los agentes),
   `formato.json` (lo que comprueba y arma el motor) y `limites.json` (consumo;
   se registra solo al abrir la rama).
2. Crear `.env_modelos_<plataforma>` con los modelos de cada función
   (`ramas/modelos.py` lista las variables). Git lo ignora.
3. Crear `<perfil del canal>.<plataforma>.json` junto al perfil del canal: voz,
   velocidad de la voz (`voice_tempo`), hashtags fijos y archivos de marca con ruta
   absoluta.
4. Correr `produccion rama <plataforma>`.

Los agentes de las ramas viven en `ramas/agentes/` y el código común en
`src/produccion/ramas/`. Las ramas tienen ejecutores propios; los de YouTube no
cambian.
