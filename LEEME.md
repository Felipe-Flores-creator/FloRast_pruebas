# Pruebas de FloRast: tiles de dron y LiDAR

Muestra lista para abrir en QGIS y para repetir. **Los datos son sintéticos**: una misma escena de
160 × 120 m (bosque, casas, camino, cultivo y suelo) en UTM 19S (EPSG:32719), creada para la prueba.

| Carpeta | Qué tiene |
|---|---|
| `vistas/` | Imágenes PNG para mirar el resultado sin abrir un SIG |
| `datos/tiles_dron/` | 4 tiles RGBA a 5 cm con traslape y bordes transparentes, en formatos distintos (franjas y teselas, LZW, Deflate y sin comprimir) |
| `datos/nube_lidar.laz` | 1,2 millones de puntos clasificados: 2 suelo, 5 vegetación, 6 edificios, 7 ruido |
| `datos/zonas.geojson` | 4 polígonos para las estadísticas |
| `resultados/` | Lo que produjo FloRast |
| `libreria/` | FloRast 0.0.3, incluido para no tener que instalarlo |
| `crear_datos/` | El script que creó los datos (necesita el Python de QGIS) |

## Repetir la prueba

Con Python 3.10 o posterior, sin instalar nada más:

```
python probar.py        (límite de 128 MiB)
python probar.py 64     (límite de 64 MiB)
```

Vuelve a escribir `resultados/`. Para probar con sus propios archivos, reemplace los de
`datos/tiles_dron/` o `datos/nube_lidar.laz` (con otra nube, ajuste también `zonas.geojson`).

## Resultados

| Archivo | Qué es |
|---|---|
| `ortomosaico.tif` | Los 4 tiles unidos. Idéntico, valor por valor, al de `gdalwarp` |
| `superficie_dsm.tif` | Altura máxima por celda de 0,5 m: techos y copas. El ruido se descarta solo |
| `terreno_dtm.tif` | Altura media por celda de 1 m usando solo los puntos de suelo |
| `densidad.tif` | Puntos por metro cuadrado |
| `altura_por_zona.csv` | Media, mínimo, máximo y desviación de la superficie en cada zona |

En `terreno_dtm.tif` las casas quedan sin dato: bajo un techo no hay puntos de suelo, y FloRast no
rellena huecos.
