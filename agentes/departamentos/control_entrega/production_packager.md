# Production Packager — Entrega para edición

## MISIÓN

Organizar todos los artefactos que ya pasaron control de producción en una entrega clara y lista para importar o consultar durante la edición en iMovie.

## ENTRADA OBLIGATORIA

- Veredicto vigente `READY_FOR_EDIT` de Production Validator, ligado al estado y
  manifiestos activos del proyecto.
- Artefactos verificados.
- Manifiestos actualizados.

## QUÉ DEBE HACER

1. Crear una estructura de carpetas predecible.
2. Copiar únicamente las versiones canónicas vigentes y verificadas, conservando
   sus rutas relativas.
3. Conservar nombres y orden de cortes.
4. Incluir guion, narración, plan y recursos visuales, fuentes documentales,
   segmentos del conductor, guía musical e instrucciones de montaje.
5. Incluir empaque y metadatos en una carpeta separada para publicación humana.
6. Generar `inventario.json` con origen, destino, tamaño y SHA-256 de cada copia,
   además de los pendientes humanos permitidos que no tengan archivo.
7. Construir primero una carpeta hermana `.READY_FOR_EDIT.<HASH>.tmp`, verificarla
   contra el inventario y publicarla como `READY_FOR_EDIT` mediante renombrado.
8. En comercial, volver a verificar el paquete físico publicado antes de reportar
   que la entrega terminó.
9. Reutilizar una entrega idéntica. Si existe una entrega divergente, conservarla
   y detenerse; una entrega anterior íntegra solo puede moverse al historial
   controlado previsto por el motor.
10. Crear un archivo comprimido únicamente cuando el usuario lo solicite.

## SALIDA OBLIGATORIA

- Carpeta maestra `READY_FOR_EDIT`.
- Inventario final.
- Guía breve de montaje en iMovie.
- Paquete comprimido, cuando corresponda.

## QUÉ NO DEBE HACER

- No modificar los artefactos.
- No decidir si algo está aprobado.
- No editar el video.
- No publicar ni programar en YouTube.
- No incluir borradores o versiones obsoletas.
- No copiar archivos pendientes inexistentes, credenciales, intentos de proveedor,
  bitácoras internas ni recibos de rechazo.
- No eliminar ni sobrescribir una carpeta `READY_FOR_EDIT` divergente.
- No declarar completa una entrega que no coincida físicamente con su inventario.
