# Resultados de la prueba 01

Generado por `comparar.py` el 2026-12-19.

- FloRast 0.0.3, Python 3.11.10
- GDAL 3.13.3 "Iowa City", released 2026/08/13
- Windows-10-10.0.26300-SP0, 16 núcleos lógicos
- 1 repeticiones por caso; memoria = máximo de todas

## Mosaico de 1 vuelo (5197 × 6473 píxeles)

| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) | Píxeles |
|---|---:|---:|---:|---|
| FloRast, límite 64 MiB | 54 MiB | 4.75 s | 4.75–4.75 s | idénticos |
| FloRast, límite 128 MiB | 97 MiB | 3.11 s | 3.11–3.11 s | idénticos |
| gdalwarp, todos los núcleos | 371 MiB | 3.57 s | 3.57–3.57 s | idénticos |
| gdalwarp, mínima memoria | 97 MiB | 12.61 s | 12.61–12.61 s | idénticos |
| gdalbuildvrt + gdal_translate | 242 MiB | 3.40 s | 3.40–3.40 s | 4604 distintos |

## Mosaico de 4 vuelos (8333 × 17047 píxeles)

| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) | Píxeles |
|---|---:|---:|---:|---|
| FloRast, límite 64 MiB | 59 MiB | 17.89 s | 17.89–17.89 s | idénticos |
| FloRast, límite 128 MiB | 100 MiB | 11.20 s | 11.20–11.20 s | idénticos |
| gdalwarp, todos los núcleos | 630 MiB | 18.70 s | 18.70–18.70 s | idénticos |
| gdalwarp, mínima memoria | 100 MiB | 90.01 s | 90.01–90.01 s | idénticos |
| gdalbuildvrt + gdal_translate | 539 MiB | 22.60 s | 22.60–22.60 s | 76920 distintos |

## Estadísticas por hectárea

| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) |
|---|---:|---:|---:|
| FloRast, límite 64 MiB | 56 MiB | 2.00 s | 2.00–2.00 s |
| gdal raster zonal-stats | 483 MiB | 3.94 s | 3.94–3.94 s |

Mayor diferencia relativa entre las dos tablas: 6.7e-14

## Control del trabajo en FloRast

- La llamada devuelve el control en 5.4 ms
- Cancelado: sí, al 10%, en 140.6 ms; archivos que quedaron: 0
- Con un límite de 4 MiB: `memoria insuficiente para el bloque 0 (Window { col: 0, row: 0, width: 512, height: 512 }) (5.5 MiB; el límite de memoria es 4.0 MiB). Aumente el límite de memoria o reduzca el tamaño de bloque`; archivos que quedaron: 0
