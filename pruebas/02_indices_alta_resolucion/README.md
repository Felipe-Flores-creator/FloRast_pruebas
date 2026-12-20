# 02 · NBR y NDVI en alta resolución

**Pregunta:** ¿cuánto mejora FloRast un índice de Sentinel-2 con aprendizaje automático, y acierta?

**Respuesta corta:** el **NBR** pasa de 20 a 10 m con una mejora clara (17 a 33 % menos error). El **NDVI** de
2,5 m se ve más nítido, pero el valor casi no mejora, y en ciudad empeora un poco.

## NBR: incendio de Viña del Mar y Quilpué

Escena del 8 de marzo de 2024, un mes después del incendio. El mar también sale rojo: en el agua el NBR no
indica fuego.

![NBR del incendio](resultados/1_nbr_incendio_vina.png)
![Detalle del borde](resultados/2_nbr_detalle_borde.png)
![Detalle de quebradas](resultados/3_nbr_detalle_quebradas.png)

### ¿Acierta?

Se empeoró la imagen a propósito, FloRast la reconstruyó y se comparó con la real.

![Comprobación del NBR](resultados/4_nbr_comprobacion.png)

## NDVI: campo y ciudad

![NDVI en campo](resultados/5_ndvi_campo.png)
![NDVI en ciudad](resultados/6_ndvi_ciudad.png)
![Comprobación del NDVI en ciudad](resultados/7_ndvi_comprobacion_ciudad.png)

## Lo medido

Error (RMSE del índice) frente al valor real. «Ampliar» es agrandar el índice con interpolación cúbica.

| Lugar | Índice | Error al ampliar | Error de FloRast | Cambio |
|---|---|---|---|---|
| Viña del Mar (incendio) | NBR, 40 → 20 m | 0,0504 | 0,0336 | **−33,3 %** |
| O'Higgins (campo) | NBR, 40 → 20 m | 0,0399 | 0,0269 | **−32,6 %** |
| Santiago (ciudad) | NBR, 40 → 20 m | 0,0717 | 0,0597 | **−16,7 %** |
| Viña del Mar | NDVI, 40 → 10 m | 0,0728 | 0,0751 | +3,1 % |
| O'Higgins | NDVI, 40 → 10 m | 0,0707 | 0,0705 | −0,3 % |
| Santiago | NDVI, 40 → 10 m | 0,1169 | 0,1251 | +7,0 % |

FloRast trabajó con un límite de 256 MiB de RAM. Los índices tardaron entre 9 y 12 s, incluida la descarga.

## Repetir la prueba

Desde esta carpeta, con internet y el entorno del [README principal](../../README.md):

```powershell
..\..\.venv\Scripts\python.exe -m pip install numpy matplotlib rasterio
..\..\.venv\Scripts\python.exe calcular.py
..\..\.venv\Scripts\python.exe graficar.py
```

Usa la copia de `libreria/` (versión en desarrollo, Windows de 64 bits): el `index` de `super_resolve` todavía
no está en PyPI.

## Archivos para abrir en QGIS (`resultados/`)

| Archivo | Qué es |
|---|---|
| `nbr_ndmi_vina_10m.tif` | Banda 1: NBR. Banda 2: NDMI. 10 m |
| `ndvi_ohiggins_2m5.tif` | NDVI de campo, 2,5 m |
| `ndvi_santiago_2m5.tif` | NDVI de ciudad, 2,5 m |
| `medicion.json` | Errores, tiempos, memoria y escenas usadas |

## Limitaciones

- El detalle añadido es una **estimación**, no una medición.
- La comprobación se hace una escala más abajo (desde 40 m), porque no hay un valor real a 10 o 2,5 m para
  estas fechas. Supone que la red acierta igual en la escala final. Para el NDVI esa escala es distinta de la de
  su entrenamiento (de 10 a 2,5 m): es una prueba más dura que el uso normal.
- El error se mide sin el agua (infrarrojo cercano menor que 0,05), donde el índice es solo ruido.
- El «antes» se obtiene promediando las bandas afinadas, porque FloRast conserva el valor de cada píxel
  original salvo redondeo.
- Es una sola fecha por lugar. El NBR de una fecha muestra lo quemado, pero la severidad se mide comparando
  con una imagen anterior al incendio.

## Datos

Sentinel-2 L2A del catálogo [Earth Search](https://earth-search.aws.element84.com/v1). Contiene datos
modificados de Copernicus Sentinel (2024 y 2026). Redes SEN2SRLite, de ESA OpenSR (CC0-1.0).
