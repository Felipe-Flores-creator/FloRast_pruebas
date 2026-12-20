# Cómo mejora FloRast la resolución con aprendizaje automático

Imágenes reales de Sentinel-2. Cada lámina muestra el mismo lugar: original, ampliación común (cúbica) y
FloRast. Las 7 y 8 comparan además con el valor real y muestran el error de cada método.

| Lámina | Qué mirar | Cómo lo hace |
|---|---|---|
| 1 y 2 · Incendio, infrarrojo y NBR | El camino y los bordes quemados | Bien: agrega detalle que existe |
| 3 y 4 · Campo, color y NDVI | Caminos y límites de parcelas | Bordes algo más nítidos; poca información nueva |
| 5 y 6 · Ciudad, color y NDVI | Calles y árboles | Más nítido, pero con puntos falsos en el NDVI, en zonas oscuras |
| 7 · Comprobación del NBR | Los mapas de error | Error medio 0,029, frente a 0,045 de la ampliación común |
| 8 · Comprobación del NDVI en ciudad | Los mapas de error | Error medio 0,096, frente a 0,087: no mejora |

Los errores medios son solo del recorte que se ve. Los de las zonas completas, el método y las limitaciones
están en la [prueba 02](../../pruebas/02_indices_alta_resolucion/README.md). Se generan con
`pruebas/02_indices_alta_resolucion/calcular.py` y `comparar_vistas.py`.
