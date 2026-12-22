# Pruebas de FloRast

Pruebas pequeñas y repetibles de [FloRast](https://github.com/Felipe-Flores-creator/FloRast), un
motor ráster en Rust que se usa desde Python y no necesita GDAL. Cada prueba trae sus datos, su
código y lo que se midió, para que cualquiera pueda repetirla y comprobarla.

![Qué gana con FloRast](pruebas/01_florast_vs_gdal/resultados/0_resumen.png)

## Pruebas

| N.º | Prueba | Qué muestra |
|---|---|---|
| 01 | [FloRast frente a GDAL](pruebas/01_florast_vs_gdal/README.md) | Une 4 vuelos de dron reales y calcula estadísticas por hectárea: mismos valores que GDAL, con un límite de memoria elegido por el usuario |
| 02 | [NBR y NDVI en alta resolución](pruebas/02_indices_alta_resolucion/README.md) | Incendio de Viña del Mar, campo y ciudad con Sentinel-2: antes, después y comprobación con el valor real |
| 04 | [Copas de árboles con una red entrenada en Rust](pruebas/04_copas_arboles/README.md) | Entrena una U-Net en Rust con 592 copas reales dibujadas a mano y la prueba en bosques que no vio, frente a un índice de verdor: IoU de copa 0,45 contra 0,42. Un encoder preentrenado no lo mejoró (0,43) |
| 05 | [Detección de árboles con DeepForest en Rust](pruebas/05_deteccion_arboles/README.md) | Corre los pesos de DeepForest en Rust puro: las mismas 688 cajas que el DeepForest original en Python (420 de 592 árboles; 4 veces más lento por ahora) |
| 06 | [Entrenar un detector de árboles propio](pruebas/06_entrenar_detector/README.md) | Ajusta DeepForest con 160 fotos, solo con FloRast: en vuelos que no vio encuentra 442 de 708 árboles, frente a 183 del original, pero con muchas cajas de más (1.745 frente a 998) |
| 07 | [Área quemada en Penco](pruebas/07_area_quemada_penco/README.md) | Entrena con un incendio y mapea el de Penco y Concepción de enero de 2026: IoU de 0,66 frente a Copernicus; un umbral de dNBR da 0,65 |

También hay una [muestra sin instalación](LEEME.md), con los resultados listos para abrir en QGIS:
`python probar.py`.

## Preparar el equipo (una sola vez)

Se necesita **Windows de 64 bits**, **Python 3.10 o posterior** y **Git**. En PowerShell:

```powershell
git clone https://github.com/Felipe-Flores-creator/FloRast_pruebas.git
cd FloRast_pruebas
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import florast; print(florast.__version__)"
```

La última línea debe mostrar `0.0.3`. Después, siga el README de la prueba que le interese.

## Qué hay en cada carpeta

| Carpeta | Contenido |
|---|---|
| `pruebas/NN_nombre/` | Una prueba: `README.md`, el script y `resultados/` con lo medido |
| `datos/` | Datos de entrada que comparten las pruebas. Son reales: ver [`FUENTES.md`](datos/FUENTES.md) |
| `descargar_datos.py` | Baja los 3 vuelos que no vienen en el repositorio (98 MB), para repetir la prueba 01 con 7 |
| `libreria/`, `probar.py`, `crear_vistas.py`, `resultados/`, `vistas/` | La muestra sin instalación |

## Agregar una prueba

1. Cree `pruebas/NN_nombre/`, con el número siguiente.
2. Incluya un `README.md` con: la pregunta, los datos, los comandos exactos, el resultado medido y
   las limitaciones.
3. Haga que el script escriba lo temporal en `salida/` (Git la ignora) y lo medido en `resultados/`.
4. Anote las versiones y el equipo, y sume una fila a la tabla de arriba.

## Licencia

FloRast es de Felipe Flores Cuadra y tiene [licencia MIT](https://github.com/Felipe-Flores-creator/FloRast/blob/main/LICENSE)
desde la versión 0.0.4. Las versiones 0.0.1 a 0.0.3 se publicaron con la licencia anterior. Los datos tienen
sus propias licencias: ver [`FUENTES.md`](datos/FUENTES.md).
