# Copas segmentadas por FloRast

Cinco fotos reales de bosques que la red **no** vio al entrenar (prueba 04, versión 2). Amarillo: copas dibujadas
a mano. Rojo: lo que marcó FloRast. IoU 1,00 sería un calce perfecto.

| Imagen | IoU | Qué se ve |
|---|---|---|
| 2 · BART | 0,77 | Funciona bien: bosque cerrado |
| 5 · TEAK_049 | 0,12 | Marca pocas copas |
| 3 · DSNY_002 | 0,02 | Casi nada acertado |
| 1 · TEAK_718 y 4 · DSNY_025 | 0,00 | Falla |

Las máscaras de estas láminas se recuperaron de las figuras de la prueba (340 píxeles en vez de 400), así que los
bordes son aproximados; el IoU es el medido en la prueba. Más detalle en
[`pruebas/04_copas_arboles`](../../pruebas/04_copas_arboles/README.md).
