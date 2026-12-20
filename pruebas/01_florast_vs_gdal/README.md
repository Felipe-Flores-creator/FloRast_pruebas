# Prueba 01: FloRast frente a GDAL

**Pregunta:** al unir vuelos de dron reales y calcular estadísticas por hectárea, ¿FloRast da lo mismo
que GDAL? ¿Y cuánta memoria usa cada uno?

## Respuesta corta

| | FloRast 0.0.3 | GDAL 3.13.3 |
|---|---|---|
| Valores del mosaico | **Idénticos a `gdalwarp`, píxel por píxel** | Referencia |
| Estadísticas por hectárea | **Iguales** (diferencia relativa máxima 7 × 10⁻¹⁴) | Referencia |
| Memoria, 1 vuelo | **54 MiB** | 97 a 371 MiB, según la configuración |
| Memoria, 4 vuelos | **59 MiB** | 100 a 630 MiB, según la configuración |
| Cómo se limita la memoria | Un número: `memory_mib=64` | Varios ajustes: caché, memoria de warp e hilos |
| Instalación | `pip install florast` | QGIS, OSGeo4W o conda |

![Memoria al unir 4 vuelos](resultados/1_memoria.png)
![Los 4 vuelos unidos](../../vistas/2_ortomosaico.png)

Los datos son reales: ver [`FUENTES.md`](../../datos/FUENTES.md).

## Repetir la prueba

**1.** [Prepare el equipo](../../README.md#preparar-el-equipo-una-sola-vez) (clonar e instalar FloRast).

**2.** Tenga GDAL. Si ya usa QGIS en Windows, lo tiene: el script lo busca en
`C:\Program Files\QGIS*` y `C:\OSGeo4W`. La parte C necesita GDAL 3.12 o posterior; con uno anterior
se omite. Hacen falta unos 12 GB libres en el disco.

**3.** Desde la raíz del repositorio:

```powershell
.\.venv\Scripts\python.exe descargar_datos.py
.\.venv\Scripts\python.exe pruebas\01_florast_vs_gdal\comparar.py
.\.venv\Scripts\python.exe pruebas\01_florast_vs_gdal\graficar.py
```

El script une 1, 2, 4 y 7 vuelos y **tarda mucho**: con 7 vuelos, una sola corrida de `gdalwarp` con mínima
memoria puede pasar de 19 minutos. Para repetir solo lo publicado aquí, cambie `CANTIDADES` a `(1, 4)` en
`comparar.py` y agregue `--repeticiones 1`. Si tiene GDAL en otra carpeta, `--gdal "C:\ruta\bin"`.

**4.** Compare su resultado con el de este documento. El script **sobrescribe**
`resultados/medicion.md` y `medicion.json`; con `git diff` verá las diferencias. Los rásters quedan en
`salida/` y se pueden abrir en QGIS.

**Qué debería coincidir:** la columna *Píxeles* y, aproximadamente, la memoria de
FloRast. La memoria de GDAL cambia con la RAM y los núcleos del equipo, y los tiempos, mucho más.

## El mismo trabajo en cada herramienta

FloRast:

```python
import glob, florast

motor = florast.Engine(memory_mib=64)                     # la memoria que puede usar
vuelos = sorted(glob.glob("datos/tiles_dron/*.tif"))
florast.mosaic(vuelos, "mosaico.tif", nodata=0, engine=motor).result()
florast.zonal_stats("mosaico.tif", "datos/zonas_dron.geojson", "zonas.csv", engine=motor).result()
```

GDAL, en su configuración de menor memoria (los vuelos van al revés porque en `gdalwarp` gana el
último, y en FloRast, el primero):

```powershell
gdalwarp -co TILED=YES -co BLOCKXSIZE=512 -co BLOCKYSIZE=512 -co COMPRESS=DEFLATE -co PREDICTOR=2 `
  --config GDAL_CACHEMAX 32 -wm 32 -dstnodata 0 `
  vuelo_rosita_serrano.tif vuelo_118.tif vuelo_117.tif vuelo_116.tif mosaico.tif
gdal raster zonal-stats --zones datos/zonas_dron.geojson --include-field nombre -b 1 `
  --stat count --stat sum --stat mean --stat min --stat max --stat stdev mosaico.tif zonas.csv
```

Es la idea general. Los comandos exactos, con la misma grilla de salida para todos, están en `comparar.py`.

## Resultados

Medido el 19 de diciembre de 2026: Intel Core i5-1240P, 8 GB de RAM, Windows 11, Python 3.11.10.
**Una sola corrida por caso**, con 1 y con 4 vuelos. Datos completos en
[`resultados/medicion.md`](resultados/medicion.md).

### A y B. Mosaico

El de 4 vuelos mide 8333 × 17047 píxeles (142 millones).

| Herramienta | Memoria, 1 vuelo | Memoria, 4 vuelos | Tiempo, 4 vuelos | Píxeles |
|---|---:|---:|---:|---|
| **FloRast, límite 64 MiB** | **54 MiB** | **59 MiB** | 18 s | idénticos |
| FloRast, límite 128 MiB | 97 MiB | 100 MiB | 11 s | idénticos |
| `gdalwarp`, mínima memoria | 97 MiB | 100 MiB | 90 s | idénticos |
| `gdalbuildvrt` + `gdal_translate` | 242 MiB | 539 MiB | 23 s | 76.920 distintos (0,05 %) |
| `gdalwarp`, todos los núcleos | 371 MiB | 630 MiB | 19 s | referencia |

![Memoria según la cantidad de vuelos](resultados/2_memoria_segun_vuelos.png)

Con 4 vuelos, FloRast usó 10,7 veces menos memoria que `gdalwarp` con todos los núcleos y 1,7 veces menos
que `gdalwarp` ajustado a mano.

**Los tiempos son orientativos:** salen de una sola corrida y el portátil varía mucho entre una y otra.

![Tiempo](resultados/3_tiempo.png)

### C. Estadísticas por hectárea

| Herramienta | Memoria | Tiempo |
|---|---:|---:|
| **FloRast, límite 64 MiB** | **56 MiB** | 2,0 s |
| `gdal raster zonal-stats` | 483 MiB | 3,9 s |

Conteo, suma, media, mínimo, máximo y desviación coinciden en las 32 zonas.

![Memoria de las estadísticas](resultados/4_zonas_memoria.png)

### D. Control del trabajo

Se midió solo en FloRast; no es una comparación con GDAL.

| Situación | Resultado |
|---|---|
| Iniciar el mosaico | La llamada vuelve en 5,4 ms y el trabajo sigue en segundo plano |
| Cancelar cuando iba en el 10 % | Se detuvo en 141 ms, sin dejar archivos a medias |
| Pedir un límite imposible (4 MiB) | Error que dice cuánta memoria falta, sin dejar archivos |

## Cómo se aseguró una comparación justa

- **Mismo trabajo:** iguales entradas, orden de prioridad, teselas de 512 px y compresión Deflate. No
  se usó el formato COG de GDAL porque además crea pirámides, que FloRast no escribe.
- **Herramientas nativas:** los programas en C++ de GDAL, no un script de Python más lento.
- **GDAL en su mejor versión:** se incluye una configuración de poca memoria y la vía con VRT.
- **Misma vara:** Windows mide la memoria privada de cada proceso y de sus hijos. No se usa lo que
  cada programa informa de sí mismo, y a FloRast se le suma Python.
- **Orden alternado:** con varias repeticiones, las herramientas se turnan.
- **Mismos píxeles de entrada:** los vuelos son JPEG, y cada programa los descomprime con redondeos algo
  distintos. Antes de medir se pasan a copias sin pérdida, con la máscara convertida en canal alfa.
- **Igualdad comprobada:** se descomprimen los mosaicos y se comparan todos los píxeles, en las 4 bandas.

## Limitaciones

- Es una sola corrida por caso, en un solo equipo. Faltan los casos de 2 y 7 vuelos.
- Los archivos tienen los mismos valores, pero no los mismos metadatos: FloRast 0.0.3 no marca la
  cuarta banda como canal alfa. Declara el 0 como "sin dato".
- La memoria de GDAL no crece sin fin: depende sobre todo de su caché, que por defecto es un 5 % de
  la RAM, y de los hilos.

## Cuándo usar cada uno

**FloRast** conviene cuando la memoria es escasa, cuando se quiere instalar con un solo `pip` o cuando
el cálculo corre dentro de una aplicación que no debe congelarse.

**GDAL** conviene para casi todo lo demás: lee muchos más formatos, funciona en Linux y macOS, cubre
muchas más operaciones y tiene décadas de uso. FloRast está en versión alfa y solo para Windows.
