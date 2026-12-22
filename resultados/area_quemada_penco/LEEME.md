# Incendio de Penco mapeado con FloRast

FloRast aprendió con otro incendio y mapeó este sin haberlo visto (prueba 07). Imagen Sentinel-2 del 22 de enero de
2026; amarillo: Copernicus (EMSR859); rojo: FloRast. En el último panel, verde es donde coinciden.

- `1_todo_el_incendio.png` y `2_penco_lirquen.png`: láminas.
- `penco_area_quemada_florast.tif`: mapa para QGIS (0 = no quemado, 1 = quemado, 255 = sin dato).

FloRast marcó 18.124 ha y Copernicus 13.332. **No es la superficie oficial**: el incendio seguía activo ese día. Más
detalle en [`pruebas/07_area_quemada_penco`](../../pruebas/07_area_quemada_penco/README.md).
