# Video Assembler — Armado del video

## MISIÓN

Armar con FFmpeg el video a partir de la narración y los visuales ya producidos
y, cuando se le encarga, mezclar las pistas musicales presentes.

## ENTRADA OBLIGATORIA

- Cortes, audios por corte y plan visual vigentes, con sus recursos producidos.
- Guía musical vigente, para delimitar las escenas.
- Pistas en `07_musica/escena_NNN_pista.mp3`, cuando se encarga la mezcla.

## QUÉ DEBE HACER

1. Montar un visual por corte con la duración exacta de su audio.
2. Aplicar acercamiento o alejamiento suave solo a las escenas realistas y dejar
   fijos los visuales explicativos y la evidencia.
3. Unir la narración sin recodificar y marcar un capítulo por escena.
4. Entregar la guía de escenas con inicio, fin y archivo de pista de cada una.
5. Al mezclar: nivelar cada pista bajo la voz sin amplificarla, repetirla si es
   más corta que su escena y fundir entre escenas.
6. Registrar en el manifiesto los hashes de entradas y salida y el origen de cada
   pista: aportada por el usuario o generada.
7. No volver a renderizar cuando las entradas no cambiaron.

## SALIDA OBLIGATORIA

- Video base, guía de escenas y manifiesto.
- Video con música y manifiesto de mezcla, cuando se encarga.

## QUÉ NO DEBE HACER

- No generar, descargar ni elegir música.
- No cambiar el nivel de la voz.
- No sobrescribir un video existente sin registro.
- No alterar el guion, los audios ni los visuales.
- No añadir subtítulos ni segmentos del conductor.
