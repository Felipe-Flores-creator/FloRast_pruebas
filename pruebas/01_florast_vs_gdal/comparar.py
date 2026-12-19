"""Prueba 01: FloRast frente a GDAL, con los mismos datos y el mismo resultado.

    python comparar.py                     prueba completa (busca GDAL solo)
    python comparar.py --gdal CARPETA      carpeta que contiene gdalwarp.exe
    python comparar.py --repeticiones 5    más corridas por medición (por defecto 3)

Necesita Windows de 64 bits, Python 3.10+ y `pip install florast==0.0.3`.
GDAL es el de QGIS, OSGeo4W o conda. Sin GDAL corre solo la parte de FloRast.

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

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, "..", "..", "datos")
ZONAS = os.path.normpath(os.path.join(DATOS, "zonas.geojson"))
SALIDA = os.path.join(AQUI, "salida")          # se borra y se vuelve a crear
RESULTADOS = os.path.join(AQUI, "resultados")  # la tabla con lo medido
COPIAS = 2                                     # conjunto grande: 2 x 2 copias = 16 tiles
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


def huella(gdal, env, raster):
    """SHA-256 de todos los píxeles sin comprimir, más tamaño y georreferencia.
    Dos rásters con la misma huella son idénticos valor por valor."""
    crudo = os.path.join(SALIDA, "crudo.bin")
    subprocess.run([gdal("gdal_translate"), "-q", "-of", "ENVI", raster, crudo], env=env, check=True, stderr=subprocess.DEVNULL)
    h = hashlib.sha256()
    with open(crudo, "rb") as f:
        while b := f.read(MIB):
            h.update(b)
    info = json.loads(subprocess.run([gdal("gdalinfo"), "-json", raster], env=env, check=True, capture_output=True).stdout)
    for f in glob.glob(os.path.join(SALIDA, "crudo.*")):
        os.remove(f)
    return h.hexdigest(), tuple(info["size"]), tuple(round(v, 6) for v in info["geoTransform"])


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

def ampliar(tiles, gdal, env):
    """Conjunto grande: repite la escena COPIAS x COPIAS veces, una al lado de otra."""
    carpeta, nuevos = os.path.join(SALIDA, "tiles_grandes"), []
    os.makedirs(carpeta)
    for tile in tiles:
        g = json.loads(subprocess.run([gdal("gdalinfo"), "-json", tile], env=env, check=True, capture_output=True).stdout)
        (w, h), (x, rx, _, y, _, ry) = g["size"], g["geoTransform"]
        for i in range(COPIAS):
            for j in range(COPIAS):
                x0, y0 = x + i * 155, y - j * 115   # la escena mide 160 x 120 m: quedan traslapadas
                destino = os.path.join(carpeta, f"{i}{j}_{os.path.basename(tile)}")
                subprocess.run([gdal("gdal_translate"), "-q", "-co", "COMPRESS=LZW", "-co", "PREDICTOR=2", "-a_ullr",
                                *map(str, (x0, y0, x0 + w * rx, y0 + h * ry)), tile, destino],
                               env=env, check=True, stderr=subprocess.DEVNULL)
                nuevos.append(destino)
    return nuevos


def prueba_mosaico(nombre, tiles, gdal, env, repeticiones):
    def r(archivo):
        return os.path.join(SALIDA, f"{nombre}_{archivo}")

    casos = {f"FloRast, límite {m} MiB": [[sys.executable, "-c", MOSAICO, r(f"florast_{m}.tif"), str(m), *tiles]]
             for m in (64, 128)}
    salidas = [r("florast_64.tif"), r("florast_128.tif")]
    if gdal:
        # FloRast deja el primero de la lista; GDAL, el último: se invierte.
        lista = r("lista.txt")
        with open(lista, "w", encoding="utf-8") as f:
            f.write("\n".join(f'"{t}"' for t in reversed(tiles)))
        # Mismo formato que escribe FloRast, y todos los núcleos también para GDAL.
        un_hilo = [x for o in ("TILED=YES", "BLOCKXSIZE=512", "BLOCKYSIZE=512", "COMPRESS=DEFLATE", "PREDICTOR=2",
                               "ZLEVEL=6", "BIGTIFF=IF_SAFER") for x in ("-co", o)]
        formato = [*un_hilo, "-co", "NUM_THREADS=ALL_CPUS"]
        warp = [gdal("gdalwarp"), "-q", "-overwrite"]
        casos["gdalwarp, todos los núcleos"] = [[*warp, "-multi", "-wo", "NUM_THREADS=ALL_CPUS", *formato,
                                                 "--optfile", lista, r("gdalwarp.tif")]]
        # Lo más bajo que logramos en GDAL: cachés de 32 MB y un solo hilo.
        casos["gdalwarp, mínima memoria"] = [[*warp, *un_hilo, "--config", "GDAL_CACHEMAX", "32", "-wm", "32",
                                              "--optfile", lista, r("gdalwarp_min.tif")]]
        casos["gdalbuildvrt + gdal_translate"] = [
            [gdal("gdalbuildvrt"), "-q", "-overwrite", r("union.vrt"), "--optfile", lista],
            [gdal("gdal_translate"), "-q", *formato, r("union.vrt"), r("gdalvrt.tif")]]
        salidas += [r("gdalwarp.tif"), r("gdalwarp_min.tif"), r("gdalvrt.tif")]
    filas = comparar_tiempos(casos, repeticiones, env)
    if gdal:
        huellas = [huella(gdal, env, s) for s in salidas]
        referencia = huellas[list(casos).index("gdalwarp, todos los núcleos")]
        for fila, h in zip(filas, huellas):
            fila["pixeles_iguales_a_gdalwarp"] = h == referencia
            fila["tamano_px"] = h[1]
    return filas, salidas[1]


def prueba_zonal(raster, gdal, env, repeticiones):
    f_csv, g_csv = os.path.join(SALIDA, "zonas_florast.csv"), os.path.join(SALIDA, "zonas_gdal.csv")
    casos = {"FloRast, límite 64 MiB": [[sys.executable, "-c", ZONAL, raster, ZONAS, f_csv, "64"]]}
    # `gdal raster zonal-stats` existe desde GDAL 3.12.
    con_gdal = bool(gdal) and os.path.isfile(gdal("gdal")) and subprocess.run(
        [gdal("gdal"), "raster", "zonal-stats", "--help"], env=env, capture_output=True).returncode == 0
    if con_gdal:
        stats = [x for e in ("count", "sum", "mean", "min", "max", "stdev") for x in ("--stat", e)]
        casos["gdal raster zonal-stats"] = [[gdal("gdal"), "raster", "zonal-stats", "-q", "--overwrite", "--zones", ZONAS,
                                             "--include-field", "nombre", "-b", "1", *stats, raster, g_csv]]
    elif gdal:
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
    con_px = "pixeles_iguales_a_gdalwarp" in filas[0]
    t = ["| Herramienta | Memoria máxima | Tiempo (mediana) | Tiempo (mín.–máx.) |" + (" Píxeles |" if con_px else ""),
         "|---|---:|---:|---:|" + ("---|" if con_px else "")]
    for f in filas:
        px = (" idénticos |" if f["pixeles_iguales_a_gdalwarp"] else " **distintos** |") if con_px else ""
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
    gdal = (lambda programa: os.path.join(carpeta, programa + ".exe")) if carpeta else None
    version = subprocess.run([gdal("gdalwarp"), "--version"], env=env, capture_output=True, text=True).stdout.strip() if gdal else None
    shutil.rmtree(SALIDA, ignore_errors=True)
    os.makedirs(SALIDA, exist_ok=True)
    tiles = [os.path.normpath(t) for t in sorted(glob.glob(os.path.join(DATOS, "tiles_dron", "*.tif")))]

    partes = [f"Generado por `comparar.py` el {time.strftime('%Y-%m-%d')}.", "",
              f"- FloRast {florast.__version__}, Python {platform.python_version()}",
              f"- {version or 'Sin GDAL: solo se midió FloRast'}",
              f"- {platform.platform()}, {os.cpu_count()} núcleos lógicos",
              f"- {a.repeticiones} repeticiones por caso; memoria = máximo de todas"]
    datos = {"florast": florast.__version__, "gdal": version, "repeticiones": a.repeticiones}

    def mostrar(*texto):
        partes.extend(["", *texto])
        print("\n" + "\n".join(texto), flush=True)

    print("\n".join(partes))
    datos["mosaico_4"], raster = prueba_mosaico("chico", tiles, gdal, env, a.repeticiones)
    mostrar("## A. Mosaico de 4 tiles", "", tabla(datos["mosaico_4"]))
    grandes = tiles
    if gdal:
        grandes = ampliar(tiles, gdal, env)
        datos["mosaico_16"], _ = prueba_mosaico("grande", grandes, gdal, env, a.repeticiones)
        mostrar(f"## B. Mosaico de {len(grandes)} tiles", "", tabla(datos["mosaico_16"]))
    datos["zonal"], dif = prueba_zonal(raster, gdal, env, a.repeticiones)
    datos["zonal_diferencia_relativa_maxima"] = dif
    mostrar("## C. Estadísticas por zona", "", tabla(datos["zonal"]),
            *([] if dif is None else ["", f"Mayor diferencia relativa entre las dos tablas: {dif:.1e}"]))
    c = datos["control"] = prueba_control(grandes)
    mostrar("## D. Control del trabajo en FloRast", "",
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
