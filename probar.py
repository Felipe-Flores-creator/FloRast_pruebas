"""Prueba de FloRast: une vuelos de dron reales y convierte una nube LiDAR real, con un límite de RAM.

Uso (Python 3.10 o posterior, Windows de 64 bits; no necesita nada más):
    python probar.py            límite de 128 MiB
    python probar.py 64         límite de 64 MiB
"""
import glob
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "libreria"))
import florast  # noqa: E402

LIMITE = int(sys.argv[1]) if len(sys.argv) > 1 else 128
DATOS, SALIDA = os.path.join(AQUI, "datos"), os.path.join(AQUI, "resultados")
os.makedirs(SALIDA, exist_ok=True)


def correr(nombre, funcion, entrada, salida, **opciones):
    motor = florast.Engine(memory_mib=LIMITE)          # la RAM que puede usar FloRast
    ruta = os.path.join(SALIDA, salida)
    job = funcion(entrada, ruta, engine=motor, **opciones)
    r = job.result()
    print(f"{nombre}: {r['elapsed']:.2f} s, reservó {motor.memory_peak / 2**20:.0f} de {LIMITE} MiB -> {salida}")
    for aviso in job.warnings():
        print("   aviso:", aviso)
    return ruta


tiles = sorted(glob.glob(os.path.join(DATOS, "tiles_dron", "*.tif")))
nube = [os.path.join(DATOS, "nube_lidar.laz")]

# Los vuelos son JPEG con el borde negro: nodata=0 evita que ese borde tape al vecino.
correr("Mosaico de dron, 5 cm", florast.mosaic, tiles, "ortomosaico.tif", nodata=0)
correr("Mosaico de dron, 25 cm", florast.mosaic, tiles, "ortomosaico_25cm.tif", nodata=0, resolution=0.25)
superficie = correr("Superficie (techos y copas)", florast.lidar_to_raster, nube, "superficie_dsm.tif", resolution=0.5)
correr("Terreno (solo suelo)", florast.lidar_to_raster, nube, "terreno_dtm.tif", resolution=1.0, statistic="mean", classes=[2])
correr("Puntos por m2", florast.lidar_to_raster, nube, "densidad.tif", resolution=1.0, statistic="density")

csv = os.path.join(SALIDA, "altura_por_zona.csv")
florast.zonal_stats(superficie, os.path.join(DATOS, "zonas_lidar.geojson"), csv).result()
print("Altura de la superficie por hectárea (m sobre el nivel del mar):")
for f in florast.read_zonal_csv(csv):
    print(f"   {f['nombre']:4} media {f['_mean']:.2f}  mín. {f['_min']:.2f}  máx. {f['_max']:.2f}")
