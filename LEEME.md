# Pruebas de FloRast: vuelos de dron y LiDAR reales

Muestra lista para abrir en QGIS y para repetir. **Los datos son reales**: cuatro vuelos de dron de
Viña del Mar y Quilpué (Chile) y una nube LiDAR de Interlaken (Suiza). Autores, licencias y cambios en
[`datos/FUENTES.md`](datos/FUENTES.md).

![Los 4 vuelos de entrada](vistas/1_vuelos_de_entrada.png)

| Carpeta | Qué tiene |
|---|---|
| `vistas/` | Imágenes PNG para mirar el resultado sin abrir un SIG |
| `datos/tiles_dron/` | 4 ortomosaicos de dron a 5 cm que se traslapan, tal como se publicaron |
| `datos/nube_lidar.laz` | 2,2 millones de puntos clasificados: 2 suelo, 3 vegetación, 6 edificios |
| `datos/zonas_*.geojson` | Cuadrículas de 100 × 100 m para las estadísticas |
| `resultados/` | Lo que produjo FloRast |
| `libreria/` | FloRast 0.0.3, incluido para no tener que instalarlo |

## Repetir la prueba

Con Python 3.10 o posterior en Windows de 64 bits, sin instalar nada más:

```
python probar.py        (límite de 128 MiB)
python probar.py 64     (límite de 64 MiB)
```

Vuelve a escribir `resultados/`. Para probar con sus propios archivos, reemplace los de
`datos/tiles_dron/` o `datos/nube_lidar.laz` (con otra nube, ajuste también `zonas_lidar.geojson`).

## Resultados

| Archivo | Qué es |
|---|---|
| `ortomosaico_25cm.tif` | Los 4 vuelos unidos, reducidos a 25 cm por píxel |
| `ortomosaico.tif` | Lo mismo a 5 cm. Pesa 171 MB, más de lo que admite GitHub: lo crea `probar.py` |
| `superficie_dsm.tif` | Altura máxima por celda de 0,5 m: techos y copas |
| `terreno_dtm.tif` | Altura media por celda de 1 m usando solo los puntos de suelo |
| `densidad.tif` | Puntos por metro cuadrado |
| `altura_por_zona.csv` | Media, mínimo, máximo y desviación de la superficie en cada hectárea |

![Superficie y terreno a partir del LiDAR](vistas/3_lidar_superficie_y_terreno.png)

En `terreno_dtm.tif` las casas quedan sin dato: bajo un techo no hay puntos de suelo, y FloRast no
rellena huecos.

En el ortomosaico se ven líneas oscuras finas en algunas uniones. Los vuelos son JPEG con una máscara
interna que FloRast 0.0.3 no aplica: `nodata=0` descarta el borde negro, pero no los píxeles casi
negros que deja la compresión.
