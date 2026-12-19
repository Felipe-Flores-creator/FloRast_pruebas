# Resultados de la prueba 01

Generado por `comparar.py` el 2026-12-18.

- FloRast 0.0.3, Python 3.11.10
- GDAL 3.13.3 "Iowa City", released 2026/08/13
- Windows-10-10.0.26300-SP0, 16 núcleos lógicos
- 3 repeticiones por caso; memoria = máximo de todas

## A. Mosaico de 4 tiles

| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) | Píxeles |
|---|---:|---:|---:|---|
| FloRast, límite 64 MiB | 62 MiB | 4.75 s | 3.22–5.10 s | idénticos |
| FloRast, límite 128 MiB | 99 MiB | 4.47 s | 4.46–4.68 s | idénticos |
| gdalwarp, todos los núcleos | 160 MiB | 4.64 s | 4.41–4.73 s | idénticos |
| gdalwarp, mínima memoria | 91 MiB | 7.78 s | 7.77–9.49 s | idénticos |
| gdalbuildvrt + gdal_translate | 132 MiB | 4.46 s | 3.94–4.47 s | idénticos |

## B. Mosaico de 16 tiles

| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) | Píxeles |
|---|---:|---:|---:|---|
| FloRast, límite 64 MiB | 68 MiB | 17.29 s | 2.43–21.01 s | idénticos |
| FloRast, límite 128 MiB | 112 MiB | 16.65 s | 1.60–19.81 s | idénticos |
| gdalwarp, todos los núcleos | 378 MiB | 16.86 s | 3.88–19.00 s | idénticos |
| gdalwarp, mínima memoria | 102 MiB | 20.24 s | 16.76–43.04 s | idénticos |
| gdalbuildvrt + gdal_translate | 266 MiB | 1.98 s | 1.71–18.29 s | idénticos |

## C. Estadísticas por zona

| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) |
|---|---:|---:|---:|
| FloRast, límite 64 MiB | 59 MiB | 0.10 s | 0.10–0.13 s |
| gdal raster zonal-stats | 80 MiB | 0.21 s | 0.20–0.21 s |

Mayor diferencia relativa entre las dos tablas: 3.4e-14

## D. Control del trabajo en FloRast

- La llamada devuelve el control en 1.8 ms
- Cancelado: sí, al 11%, en 67.7 ms; archivos que quedaron: 0
- Con un límite de 4 MiB: `memoria insuficiente para el bloque 0 (Window { col: 0, row: 0, width: 512, height: 512 }) (13.4 MiB; el límite de memoria es 4.0 MiB). Aumente el límite de memoria o reduzca el tamaño de bloque`; archivos que quedaron: 0
