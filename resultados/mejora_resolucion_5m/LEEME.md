# Resolución a elegir: 10 o 5 m

Láminas de `pruebas/03_resolucion_5m` (`calcular.py` y luego `graficar.py`), con escenas reales de Sentinel-2
que las redes **no** vieron al entrenar. Ahora `florast.super_resolve(..., resolution=5)` entrega las diez
bandas o cualquier índice (NDVI, NBR, NDMI…) a 5 m, dentro del límite de memoria del `Engine`.

| Lámina | Qué muestra |
|---|---|
| 1 | NBR del incendio de Viña del Mar: original de 20 m, FloRast a 10 m y a 5 m |
| 2 | NBR a 5 m: ampliación común (cúbica) frente a FloRast |
| 3 y 4 | Campo (O'Higgins): color y NDVI de 10 m a 5 m |
| 5 y 6 | Ciudad (Santiago): color y NDVI de 10 m a 5 m |
| 7 y 8 | **¿Acierta?** Se empeora la imagen real, FloRast la reconstruye y se compara con la real. Abajo, el error: negro es acierto |

Error (RMSE) frente al valor real, en la comprobación de las láminas 7 y 8:

| Zona | NBR, ampliación común | NBR, FloRast | NDVI, ampliación común | NDVI, FloRast |
|---|---|---|---|---|
| Viña del Mar (incendio) | 0,077 | **0,055** (−28 %) | 0,033 | **0,030** (−9 %) |
| O'Higgins (campo) | 0,077 | **0,049** (−36 %) | 0,036 | **0,028** (−22 %) |
| Santiago (ciudad) | 0,116 | **0,091** (−21 %) | 0,073 | **0,066** (−9 %) |

Límites: el detalle fino es una estimación de la red; el promedio de cada píxel original se conserva. En la
única imagen con 2,5 m reales que hay, el NDVI a 5 m mejora solo un 5 %: en uso normal la ganancia puede ser
menor que en esta comprobación. Medición de tiempo y memoria: `pruebas/03_resolucion_5m/resultados/medicion.json`.

Contiene datos modificados de Copernicus Sentinel-2. Procesado con FloRast.
