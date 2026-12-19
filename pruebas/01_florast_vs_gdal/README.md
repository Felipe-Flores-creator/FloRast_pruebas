# Prueba 01: FloRast frente a GDAL

**Pregunta:** al unir los tiles de un dron y calcular estadísticas por zona, ¿FloRast da lo mismo que
GDAL? ¿Y cuánta memoria usa cada uno?

## Respuesta corta

| | FloRast 0.0.3 | GDAL 3.13.3 |
|---|---|---|
| Valores del mosaico | **Idénticos, píxel por píxel** | Referencia |
| Estadísticas por zona | **Iguales** (diferencia máxima 3 × 10⁻¹⁴) | Referencia |
| Memoria, 4 tiles | **62 MiB** | 91 a 160 MiB, según la configuración |
| Memoria, 16 tiles | **68 MiB** | 102 a 378 MiB, según la configuración |
| Cómo se limita la memoria | Un número: `memory_mib=64` | Varios ajustes: caché, memoria de warp e hilos |
| Instalación | `pip install florast` | QGIS, OSGeo4W o conda |
| Tiempo del mosaico | Sin diferencia demostrable en esta prueba | |

![Los 4 tiles ya unidos. El magenta marca la zona sin dato](../../vistas/2_ortomosaico.png)

## Repetir la prueba

**1.** [Prepare el equipo](../../README.md#preparar-el-equipo-una-sola-vez) (clonar e instalar FloRast).

**2.** Tenga GDAL. Si ya usa QGIS en Windows, lo tiene: el script lo busca en
`C:\Program Files\QGIS*` y `C:\OSGeo4W`. La parte C necesita GDAL 3.12 o posterior; con uno anterior
se omite. Sin GDAL, el script mide solo FloRast y no compara.

**3.** Desde la raíz del repositorio:

```powershell
.\.venv\Scripts\python.exe pruebas\01_florast_vs_gdal\comparar.py
```

Tardó unos 5 minutos en el equipo de referencia. Cierre antes los programas pesados. Para una pasada
rápida agregue `--repeticiones 1`; si tiene GDAL en otra carpeta, `--gdal "C:\ruta\bin"`.

**4.** Compare su resultado con el de este documento. El script **sobrescribe**
`resultados/medicion.md` y `medicion.json`; con `git diff` verá las diferencias. Los rásters quedan en
`salida/` y se pueden abrir en QGIS.

**Qué debería coincidir:** la columna *Píxeles* (`idénticos`) y, aproximadamente, la memoria de
FloRast. La memoria de GDAL cambia con la RAM y los núcleos del equipo, y los tiempos, mucho más.

## El mismo trabajo en cada herramienta

FloRast:

```python
import glob, florast

motor = florast.Engine(memory_mib=64)                     # la memoria que puede usar
tiles = sorted(glob.glob("datos/tiles_dron/*.tif"))
florast.mosaic(tiles, "mosaico.tif", engine=motor).result()
florast.zonal_stats("mosaico.tif", "datos/zonas.geojson", "zonas.csv", engine=motor).result()
```

GDAL, en su configuración de menor memoria (los tiles van al revés porque en `gdalwarp` gana el
último, y en FloRast, el primero):

```powershell
gdalwarp -co TILED=YES -co BLOCKXSIZE=512 -co BLOCKYSIZE=512 -co COMPRESS=DEFLATE -co PREDICTOR=2 `
  --config GDAL_CACHEMAX 32 -wm 32 `
  datos/tiles_dron/tile_4.tif datos/tiles_dron/tile_3.tif datos/tiles_dron/tile_2.tif datos/tiles_dron/tile_1.tif mosaico.tif
gdal raster zonal-stats --zones datos/zonas.geojson --include-field nombre -b 1 `
  --stat count --stat sum --stat mean --stat min --stat max --stat stdev mosaico.tif zonas.csv
```

## Resultados

Medido el 18 de diciembre de 2026: Intel Core i5-1240P, 8 GB de RAM, Windows 11, Python 3.11.10.
Tres repeticiones; la memoria es el máximo y el tiempo, la mediana. Datos completos en
[`resultados/medicion.md`](resultados/medicion.md).

### A y B. Mosaico

El conjunto de 16 tiles repite la misma escena 2 × 2 veces.

| Herramienta | Memoria, 4 tiles | Memoria, 16 tiles | Píxeles |
|---|---:|---:|---|
| **FloRast, límite 64 MiB** | **62 MiB** | **68 MiB** | idénticos |
| FloRast, límite 128 MiB | 99 MiB | 112 MiB | idénticos |
| `gdalwarp`, mínima memoria | 91 MiB | 102 MiB | idénticos |
| `gdalbuildvrt` + `gdal_translate` | 132 MiB | 266 MiB | idénticos |
| `gdalwarp`, todos los núcleos | 160 MiB | 378 MiB | referencia |

Con 4 veces más datos, FloRast pasó de 62 a 68 MiB. Frente a `gdalwarp` con todos los núcleos usó 5,6
veces menos memoria; frente a `gdalwarp` ajustado a mano, 1,5 veces menos.

La cifra supera por poco los 64 MiB porque es la del **proceso completo**: el límite rige para el motor
de FloRast, y Python ocupa algo más.

**Tiempo: no concluyente.** Con 16 tiles, el mismo comando de FloRast tardó entre 2 y 21 s, y el de
`gdalwarp` entre 4 y 19 s: el portátil varía más que las herramientas. Esta prueba no demuestra que
FloRast sea más rápido uniendo tiles.

### C. Estadísticas por zona

| Herramienta | Memoria | Tiempo |
|---|---:|---:|
| **FloRast, límite 64 MiB** | **59 MiB** | **0,10 s** |
| `gdal raster zonal-stats` | 80 MiB | 0,21 s |

Conteo, suma, media, mínimo, máximo y desviación coinciden en las 4 zonas. Aquí los tiempos sí fueron
estables, pero son décimas de segundo e incluyen el arranque de cada programa: no permiten
extrapolar a archivos grandes.

### D. Control del trabajo

Se midió solo en FloRast; no es una comparación con GDAL.

| Situación | Resultado |
|---|---|
| Iniciar el mosaico | La llamada vuelve en 1,8 ms y el trabajo sigue en segundo plano |
| Cancelar cuando iba en el 11 % | Se detuvo en 68 ms, sin dejar archivos a medias |
| Pedir un límite imposible (4 MiB) | Error que dice cuánta memoria falta, sin dejar archivos |

## Cómo se aseguró una comparación justa

- **Mismo trabajo:** iguales entradas, orden de prioridad, teselas de 512 px y compresión Deflate. No
  se usó el formato COG de GDAL porque además crea pirámides, que FloRast no escribe.
- **Herramientas nativas:** los programas en C++ de GDAL, no un script de Python más lento.
- **GDAL en su mejor versión:** se incluye una configuración de poca memoria y la vía con VRT.
- **Misma vara:** Windows mide la memoria privada de cada proceso y de sus hijos. No se usa lo que
  cada programa informa de sí mismo, y a FloRast se le suma Python.
- **Orden alternado:** las herramientas se turnan en cada repetición.
- **Igualdad comprobada:** se descomprimen todos los píxeles y se comparan su SHA-256, el tamaño y la
  georreferencia.

## Limitaciones

- Los datos son sintéticos y pequeños. Prueban el método, no todos los casos reales.
- Es un solo equipo.
- Los archivos tienen los mismos valores, pero no los mismos metadatos: FloRast 0.0.3 no marca la
  cuarta banda como canal alfa. Declara el 0 como "sin dato".
- La memoria de GDAL no crece sin fin: depende sobre todo de su caché, que por defecto es un 5 % de
  la RAM, y de los hilos.

## Cuándo usar cada uno

**FloRast** conviene cuando la memoria es escasa, cuando se quiere instalar con un solo `pip` o cuando
el cálculo corre dentro de una aplicación que no debe congelarse.

**GDAL** conviene para casi todo lo demás: lee muchos más formatos, funciona en Linux y macOS, cubre
muchas más operaciones y tiene décadas de uso. FloRast está en versión alfa y solo para Windows.
