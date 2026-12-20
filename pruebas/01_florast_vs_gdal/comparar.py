"""Prueba 01: FloRast frente a GDAL, uniendo 1, 2, 4 y 7 vuelos de dron reales.

    python comparar.py                     prueba completa (busca GDAL solo)
    python comparar.py --gdal CARPETA      carpeta que contiene gdalwarp.exe
    python comparar.py --repeticiones 5    más corridas por medición (por defecto 3)

Necesita Windows de 64 bits, Python 3.10+, `pip install -r requirements.txt`, los
vuelos de `descargar_datos.py` y unos 12 GB libres en el disco.
GDAL es el de QGIS, OSGeo4W o conda.

Cada herramienta corre en su propio proceso. La memoria es el máximo de memoria
privada de ese proceso Y de sus hijos, medido por Windows (un "job object"), no
lo que cada programa dice de sí mismo. En FloRast incluye a Python.
"""
import argparse
import csv
import ctypes
import ctypes.wintypes as wt
import glob
import hashlib
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, "..", "..", "datos")
ZONAS = os.path.normpath(os.path.join(DATOS, "zonas_dron.geojson"))
SALIDA = os.path.join(AQUI, "salida")          # se borra y se vuelve a crear
RESULTADOS = os.path.join(AQUI, "resultados")  # la tabla con lo medido
VUELOS = ["118", "rosita_serrano", "117", "116", "111", "110", "119"]  # el primero tiene prioridad
CANTIDADES = (1, 2, 4, 7)
MIB = 2**20

# Lo que ejecuta el proceso de FloRast: es todo el código que hace falta.
MOSAICO = """import sys, florast
salida, limite, *tiles = sys.argv[1:]
motor = florast.Engine(memory_mib=int(limite))
florast.mosaic(tiles, salida, engine=motor).result()"""
ZONAL = """import sys, florast
raster, zonas, salida, limite = sys.argv[1:]
motor = florast.Engine(memory_mib=int(limite))
florast.zonal_stats(raster, zonas, salida, band=1, engine=motor).result()"""


# --- 1. Medir un proceso -----------------------------------------------------

class LimitesJob(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    _fields_ = [("_", ctypes.c_byte * 112), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t),
                ("c", ctypes.c_size_t), ("pico", ctypes.c_size_t)]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateJobObjectW.restype = wt.HANDLE
k32.CreateJobObjectW.argtypes = [wt.LPVOID, wt.LPCWSTR]
k32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
k32.QueryInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, wt.LPVOID, wt.DWORD, wt.LPVOID]
k32.CloseHandle.argtypes = [wt.HANDLE]
ntdll = ctypes.WinDLL("ntdll")
ntdll.NtResumeProcess.argtypes = [wt.HANDLE]


def medir(*pasos, env=None):
    """Corre uno o más comandos seguidos. Devuelve (segundos, MiB máximos)."""
    job = k32.CreateJobObjectW(None, None)
    t = time.perf_counter()
    for orden in pasos:
        # Nace suspendido (4) para que nada ocurra antes de empezar a medir.
        p = subprocess.Popen(orden, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", creationflags=4)
        if not k32.AssignProcessToJobObject(job, int(p._handle)):
            p.kill()
            raise ctypes.WinError(ctypes.get_last_error())
        ntdll.NtResumeProcess(int(p._handle))
        texto = p.communicate()[0]
        if p.returncode:
            sys.exit(f"Falló: {orden[0]}\n{texto[-2000:]}")
    t = time.perf_counter() - t
    info = LimitesJob()
    if not k32.QueryInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info), None):
        raise ctypes.WinError(ctypes.get_last_error())
    k32.CloseHandle(job)
    return t, info.pico / MIB


def comparar_tiempos(casos, repeticiones, env):
    """Alterna las herramientas en cada vuelta, para que el calor del equipo o
    la caché del disco no favorezcan siempre a la misma."""
    medidas = {nombre: [] for nombre in casos}
    for _ in range(repeticiones):
        for nombre, pasos in casos.items():
            medidas[nombre].append(medir(*pasos, env=env))
    filas = []
    for nombre, m in medidas.items():
        s, mem = [x[0] for x in m], [x[1] for x in m]
        filas.append({"caso": nombre, "memoria_mib": round(max(mem)), "segundos": round(statistics.median(s), 2),
                      "segundos_min": round(min(s), 2), "segundos_max": round(max(s), 2)})
    return filas


# --- 2. Encontrar GDAL y verificar los resultados ----------------------------

def buscar_gdal(carpeta):
    en_path = shutil.which("gdalwarp")
    candidatas = [carpeta] if carpeta else [
        *([os.path.dirname(en_path)] if en_path else []),
        *sorted(glob.glob(r"C:\Program Files\QGIS*\bin"), key=lambda r: [int(n) for n in re.findall(r"\d+", r)], reverse=True),
        r"C:\OSGeo4W\bin"]
    for c in candidatas:
        if os.path.isfile(os.path.join(c, "gdalwarp.exe")):
            env = dict(os.environ, PATH=c + ";" + os.environ["PATH"])
            raiz = os.path.dirname(c)
            # Evita mezclar con el PROJ de otro programa (por ejemplo, PostGIS).
            for var, rel in (("PROJ_DATA", r"share\proj"), ("GDAL_DATA", r"apps\gdal\share\gdal")):
                if os.path.isdir(os.path.join(raiz, rel)):
                    env[var] = os.path.join(raiz, rel)
            return c, env
    if carpeta:
        sys.exit(f"No hay gdalwarp.exe en {carpeta}")
    return None, None


def info(gdal, env, raster):
    """Tamaño y extensión (oeste, sur, este, norte) de un ráster."""
    i = json.loads(subprocess.run([gdal("gdalinfo"), "-json", raster], env=env, check=True, capture_output=True).stdout)
    (w, h), (x, rx, _, y, _, ry) = i["size"], i["geoTransform"]
    return w, h, (x, y + h * ry, x + w * rx, y)


def abrir_crudo(gdal, env, raster, nombre):
    """Descomprime el ráster a un archivo sin formato y lo abre sin cargarlo en memoria."""
    crudo = os.path.join(SALIDA, nombre)
    subprocess.run([gdal("gdal_translate"), "-q", "-of", "ENVI", raster, crudo], env=env, check=True, stderr=subprocess.DEVNULL)
    w, h, _ = info(gdal, env, raster)
    return np.memmap(crudo, dtype="uint8", mode="r", shape=(4, h, w))


def pixeles_distintos(a, b):
    """Cuántos píxeles difieren en al menos una de las 4 bandas."""
    if a.shape != b.shape:
        sys.exit(f"Los mosaicos no tienen el mismo tamaño: {a.shape} y {b.shape}")
    return sum(int((a[:, f:f + 512] != b[:, f:f + 512]).any(axis=0).sum()) for f in range(0, a.shape[1], 512))


def leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return {fila["nombre"]: fila for fila in csv.DictReader(f)}


def diferencia_zonal(florast_csv, gdal_csv):
    """Mayor diferencia relativa entre las dos tablas, en todas las zonas."""
    a, b, peor = leer(florast_csv), leer(gdal_csv), 0.0
    assert a.keys() == b.keys(), "las tablas no tienen las mismas zonas"
    for zona in a:
        for e in ("count", "sum", "mean", "min", "max", "stdev"):
            x, y = float(a[zona]["_" + e]), float(b[zona][e])
            peor = max(peor, abs(x - y) / max(abs(y), 1e-12))
    return peor


# --- 3. Las pruebas ----------------------------------------------------------

def preparar(gdal, env):
    """Copia sin pérdida de cada vuelo, con su máscara interna convertida en canal alfa.

    Los originales son JPEG: cada programa los descomprime con redondeos un poco
    distintos, y FloRast 0.0.3 no aplica la máscara interna. Así ambos parten
    exactamente de los mismos píxeles, que son los del vuelo."""
    carpeta, listos = os.path.join(SALIDA, "vuelos"), []
    os.makedirs(carpeta)
    for v in VUELOS:
        nombre = f"vuelo_{v}.tif"
        origen = next((r for c in ("tiles_dron", "tiles_dron_extra")
                       if os.path.isfile(r := os.path.join(DATOS, c, nombre))), None)
        if not origen:
            sys.exit(f"Falta {nombre}. Ejecute antes: python descargar_datos.py")
        destino = os.path.join(carpeta, nombre)
        subprocess.run([gdal("gdal_translate"), "-q", "-b", "1", "-b", "2", "-b", "3", "-b", "mask", "-colorinterp_4", "alpha",
                        "-co", "TILED=YES", "-co", "COMPRESS=DEFLATE", "-co", "PREDICTOR=2", "-co", "NUM_THREADS=ALL_CPUS",
                        origen, destino], env=env, check=True)
        listos.append(destino)
    return listos


def prueba_mosaico(tiles, gdal, env, repeticiones):
    def r(archivo):
        return os.path.join(SALIDA, archivo)

    # Una corrida sin medir: da la grilla de salida, que se le exige igual a GDAL.
    subprocess.run([sys.executable, "-c", MOSAICO, r("florast_64.tif"), "64", *tiles], env=env, check=True)
    w, h, extension = info(gdal, env, r("florast_64.tif"))
    te = ["-te", *map(repr, extension)]
    salidas = {"FloRast, límite 64 MiB": r("florast_64.tif"), "FloRast, límite 128 MiB": r("florast_128.tif")}
    casos = {f"FloRast, límite {m} MiB": [[sys.executable, "-c", MOSAICO, r(f"florast_{m}.tif"), str(m), *tiles]]
             for m in (64, 128)}
    # FloRast deja el primero de la lista; GDAL, el último: se invierte.
    lista = r("lista.txt")
    with open(lista, "w", encoding="utf-8") as f:
        f.write("\n".join(f'"{t}"' for t in reversed(tiles)))
    # Mismo formato y mismo "sin dato" que escribe FloRast.
    un_hilo = [x for o in ("TILED=YES", "BLOCKXSIZE=512", "BLOCKYSIZE=512", "COMPRESS=DEFLATE", "PREDICTOR=2",
                           "ZLEVEL=6", "BIGTIFF=IF_SAFER") for x in ("-co", o)]
    formato = [*un_hilo, "-co", "NUM_THREADS=ALL_CPUS"]
    warp = [gdal("gdalwarp"), "-q", "-overwrite", "-dstnodata", "0", *te, "-ts", str(w), str(h)]
    casos["gdalwarp, todos los núcleos"] = [[*warp, "-multi", "-wo", "NUM_THREADS=ALL_CPUS", *formato,
                                             "--optfile", lista, r("gdalwarp.tif")]]
    # Lo más bajo que logramos en GDAL: cachés de 32 MB y un solo hilo.
    casos["gdalwarp, mínima memoria"] = [[*warp, *un_hilo, "--config", "GDAL_CACHEMAX", "32", "-wm", "32",
                                          "--optfile", lista, r("gdalwarp_min.tif")]]
    oeste, sur, este, norte = extension
    casos["gdalbuildvrt + gdal_translate"] = [
        [gdal("gdalbuildvrt"), "-q", "-overwrite", "-resolution", "user", "-tr", repr((este - oeste) / w), repr((norte - sur) / h),
         *te, r("union.vrt"), "--optfile", lista],
        [gdal("gdal_translate"), "-q", *formato, r("union.vrt"), r("gdalvrt.tif")]]
    salidas.update({"gdalwarp, todos los núcleos": r("gdalwarp.tif"), "gdalwarp, mínima memoria": r("gdalwarp_min.tif"),
                    "gdalbuildvrt + gdal_translate": r("gdalvrt.tif")})
    filas = comparar_tiempos(casos, repeticiones, env)
    referencia = abrir_crudo(gdal, env, salidas["gdalwarp, todos los núcleos"], "referencia.bin")
    for fila in filas:
        otro = abrir_crudo(gdal, env, salidas[fila["caso"]], "otro.bin")
        fila["pixeles_distintos"] = pixeles_distintos(otro, referencia)
        del otro
    del referencia
    for f in glob.glob(r("referencia.*")) + glob.glob(r("otro.*")):
        os.remove(f)
    return {"vuelos": len(tiles), "ancho": w, "alto": h, "filas": filas}, salidas["FloRast, límite 64 MiB"]


def prueba_zonal(raster, gdal, env, repeticiones):
    f_csv, g_csv = os.path.join(SALIDA, "zonas_florast.csv"), os.path.join(SALIDA, "zonas_gdal.csv")
    casos = {"FloRast, límite 64 MiB": [[sys.executable, "-c", ZONAL, raster, ZONAS, f_csv, "64"]]}
    # `gdal raster zonal-stats` existe desde GDAL 3.12.
    con_gdal = os.path.isfile(gdal("gdal")) and subprocess.run(
        [gdal("gdal"), "raster", "zonal-stats", "--help"], env=env, capture_output=True).returncode == 0
    if con_gdal:
        stats = [x for e in ("count", "sum", "mean", "min", "max", "stdev") for x in ("--stat", e)]
        casos["gdal raster zonal-stats"] = [[gdal("gdal"), "raster", "zonal-stats", "-q", "--overwrite", "--zones", ZONAS,
                                             "--include-field", "nombre", "-b", "1", *stats, raster, g_csv]]
    else:
        print("   (este GDAL no trae `gdal raster zonal-stats`: se omite la comparación zonal)")
    filas = comparar_tiempos(casos, repeticiones, env)
    return filas, (diferencia_zonal(f_csv, g_csv) if con_gdal else None)


def prueba_control(tiles):
    """Lo que pasa mientras FloRast trabaja, cuando se cancela y cuando no cabe."""
    import florast
    r = {}
    carpeta = os.path.join(SALIDA, "control")
    os.makedirs(carpeta)
    t = time.perf_counter()
    job = florast.mosaic(tiles, os.path.join(carpeta, "cancelado.tif"), engine=florast.Engine(memory_mib=64))
    r["llamada_vuelve_ms"] = round((time.perf_counter() - t) * 1000, 1)
    while not job.done and job.progress()["fraction"] < 0.1:
        time.sleep(0.005)
    r["avance_al_cancelar"] = round(job.progress()["fraction"], 2)
    t = time.perf_counter()
    job.cancel()
    try:
        job.result()
        r["cancelado"] = False      # terminó antes de alcanzar a cancelarlo
    except florast.CancelledError:
        r["cancelado"] = True
    r["cancelar_ms"] = round((time.perf_counter() - t) * 1000, 1)
    r["archivos_tras_cancelar"] = os.listdir(carpeta)
    try:
        florast.mosaic(tiles, os.path.join(carpeta, "no_cabe.tif"), engine=florast.Engine(memory_mib=4)).result()
        r["error_sin_memoria"] = None
    except florast.OutOfMemoryError as e:
        r["error_sin_memoria"] = str(e)
    r["archivos_tras_error"] = os.listdir(carpeta)
    return r


# --- 4. Informe --------------------------------------------------------------

def tabla(filas):
    con_px = "pixeles_distintos" in filas[0]
    t = ["| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) |" + (" Píxeles |" if con_px else ""),
         "|---|---:|---:|---:|" + ("---|" if con_px else "")]
    for f in filas:
        px = ""
        if con_px:
            px = " idénticos |" if not f["pixeles_distintos"] else f" {f['pixeles_distintos']} distintos |"
        t.append(f"| {f['caso']} | {f['memoria_mib']} MiB | {f['segundos']:.2f} s | "
                 f"{f['segundos_min']:.2f}–{f['segundos_max']:.2f} s |{px}")
    return "\n".join(t)


def main():
    p = argparse.ArgumentParser(description="Compara FloRast con GDAL")
    p.add_argument("--gdal", help="carpeta que contiene gdalwarp.exe")
    p.add_argument("--repeticiones", type=int, default=3)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    import florast

    carpeta, env = buscar_gdal(a.gdal)
    if not carpeta:
        sys.exit("No se encontró GDAL. Indíquelo con --gdal, o use `python probar.py`, que no lo necesita.")

    def gdal(programa):
        return os.path.join(carpeta, programa + ".exe")

    version = subprocess.run([gdal("gdalwarp"), "--version"], env=env, capture_output=True, text=True).stdout.strip()
    shutil.rmtree(SALIDA, ignore_errors=True)
    os.makedirs(SALIDA, exist_ok=True)
    tiles = preparar(gdal, env)

    partes = [f"Generado por `comparar.py` el {time.strftime('%Y-%m-%d')}.", "",
              f"- FloRast {florast.__version__}, Python {platform.python_version()}",
              f"- {version}",
              f"- {platform.platform()}, {os.cpu_count()} núcleos lógicos",
              f"- {a.repeticiones} repeticiones por caso; memoria = máximo de todas"]
    datos = {"florast": florast.__version__, "gdal": version, "repeticiones": a.repeticiones}

    def mostrar(*texto):
        partes.extend(["", *texto])
        print("\n" + "\n".join(texto), flush=True)

    print("\n".join(partes))
    datos["mosaicos"] = []
    for n in CANTIDADES:
        m, raster = prueba_mosaico(tiles[:n], gdal, env, a.repeticiones)
        datos["mosaicos"].append(m)
        mostrar(f"## Mosaico de {n} vuelo{'s' if n > 1 else ''} ({m['ancho']} × {m['alto']} píxeles)", "", tabla(m["filas"]))
        if n == 4:      # la cuadrícula de zonas cubre los 4 vuelos que vienen en el repositorio
            raster_zonas = os.path.join(SALIDA, "mosaico_4.tif")
            shutil.copyfile(raster, raster_zonas)
    datos["zonal"], dif = prueba_zonal(raster_zonas, gdal, env, a.repeticiones)
    datos["zonal_diferencia_relativa_maxima"] = dif
    mostrar("## Estadísticas por hectárea", "", tabla(datos["zonal"]),
            *([] if dif is None else ["", f"Mayor diferencia relativa entre las dos tablas: {dif:.1e}"]))
    c = datos["control"] = prueba_control(tiles)
    mostrar("## Control del trabajo en FloRast", "",
            f"- La llamada devuelve el control en {c['llamada_vuelve_ms']} ms",
            f"- Cancelado: {'sí' if c['cancelado'] else 'no, terminó antes'}, al {c['avance_al_cancelar']:.0%}, "
            f"en {c['cancelar_ms']} ms; archivos que quedaron: {len(c['archivos_tras_cancelar'])}",
            f"- Con un límite de 4 MiB: `{c['error_sin_memoria']}`; archivos que quedaron: {len(c['archivos_tras_error'])}")

    os.makedirs(RESULTADOS, exist_ok=True)
    with open(os.path.join(RESULTADOS, "medicion.md"), "w", encoding="utf-8") as f:
        f.write("# Resultados de la prueba 01\n\n" + "\n".join(partes) + "\n")
    with open(os.path.join(RESULTADOS, "medicion.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    print(f"\nGuardado en {RESULTADOS}")


if __name__ == "__main__":
    main()
