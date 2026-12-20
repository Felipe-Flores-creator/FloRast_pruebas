"""Prueba 03: índices a 5 m con las redes entrenadas para FloRast, sobre escenas reales.

    python calcular.py      (necesita internet la primera vez; escribe resultados/ y salida/)
    python graficar.py      (láminas en resultados/mejora_resolucion_5m/ de la raíz)
"""
import json
import os
import sys

import numpy as np
import rasterio
from rasterio.transform import from_origin

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "libreria"))  # versión en desarrollo, con resolution=5
import florast  # noqa: E402

SALIDA, RES = os.path.join(AQUI, "salida"), os.path.join(AQUI, "resultados")
LIMITE = 256
ORDEN = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12"]
DIEZ = ["B02", "B03", "B04", "B08"]
# nombre: (región, día). Ninguna se usó para entrenar las redes.
LUGARES = {
    "vina": ((-71.52, -33.075, -71.46, -33.035), "2024-03-08"),
    "ohiggins": ((-71.085, -34.433, -71.063, -34.415), "2026-02-16"),
    "santiago": ((-70.650, -33.449, -70.628, -33.431), "2026-02-06"),
}


def correr(ruta, **opciones):
    motor = florast.Engine(memory_mib=LIMITE)
    job = florast.super_resolve(ruta, engine=motor, **opciones)
    r = job.result()
    i = job.report()
    mib = motor.memory_peak / 2**20
    print(f"{os.path.basename(ruta)}: {r['elapsed']:.1f} s, {mib:.0f} de {LIMITE} MiB, {i['width']} x {i['height']} "
          f"píxeles de {i['pixel_size']} m")
    return {"escena": i["scene"], "segundos": round(r["elapsed"], 1), "mib": round(mib), "pixel_m": i["pixel_size"]}


def leer(ruta):
    with rasterio.open(ruta) as d:
        return np.stack([d.read(i + 1) * d.scales[i] + d.offsets[i] for i in range(d.count)])


def promedio(a, f):
    h, w = a.shape[-2] // f * f, a.shape[-1] // f * f
    return a[..., :h, :w].reshape(*a.shape[:-2], h // f, f, w // f, f).mean((-3, -1))


def indice(a, b):
    a, b = np.maximum(a, 0), np.maximum(b, 0)
    with np.errstate(all="ignore"):
        return (a - b) / (a + b)


def suave(a, f):
    """Interpolación cúbica (Catmull-Rom): la forma habitual de ampliar."""
    def eje(a):
        n = a.shape[0]
        x = (np.arange(n * f) + 0.5) / f - 0.5
        k = np.floor(x).astype(int)
        t = (x - k)[:, None]
        p = [((2 - t) * t - 1) * t / 2, ((3 * t - 5) * t * t + 2) / 2, ((4 - 3 * t) * t + 1) * t / 2, (t - 1) * t * t / 2]
        return sum(pi * a[np.clip(k + i - 1, 0, n - 1)] for i, pi in enumerate(p))
    return eje(eje(np.nan_to_num(a)).T).T


def comprobar(lugar):
    """Empeora las bandas reales, FloRast las reconstruye a la escala de 5 m y se compara con las reales.

    NBR: SWIR de 20 a 80 m y guía de 10 a 40 m, reconstruido a 20 m (como de 20 a 5 m).
    NDVI: de 10 a 20 m, reconstruido a 10 m (como de 10 a 5 m).
    Los archivos empeorados se escriben con píxel de 10 y 20 m, que es lo que esperan las redes."""
    b = dict(zip(ORDEN, leer(os.path.join(SALIDA, f"bandas_{lugar}.tif"))))
    lado = min(b["B04"].shape) // 32 * 32
    diez = {n: b[n][:lado, :lado] for n in DIEZ}
    veinte = {n: promedio(b[n][:lado, :lado], 2) for n in ORDEN if n not in DIEZ}

    def reconstruir(bandas, nombre, **op):
        archivos = {}
        for n, a in bandas.items():
            archivos[n] = os.path.join(SALIDA, f"peor_{n}.tif")
            px = 10 if n in DIEZ else 20
            with rasterio.open(archivos[n], "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1,
                               dtype="float32", crs="EPSG:32719", transform=from_origin(3e5, 62e5, px, px)) as d:
                d.write(a.astype("float32"), 1)
        ruta = os.path.join(SALIDA, nombre)
        correr(ruta, bands=archivos, **op)
        with rasterio.open(ruta) as d:
            return d.read(1)

    nir20 = promedio(diez["B08"], 2)
    casos = {}
    entrada = {n: promedio(a, 4) for n, a in diez.items()} | {n: promedio(a, 4) for n, a in veinte.items()}
    casos["nbr"] = (indice(promedio(entrada["B08"], 2), entrada["B12"]), 4,
                    reconstruir(entrada, "v_nbr.tif", index="nbr", resolution=5), indice(nir20, veinte["B12"]), nir20)
    entrada = {n: promedio(a, 2) for n, a in diez.items()}
    casos["ndvi"] = (indice(entrada["B08"], entrada["B04"]), 2,
                     reconstruir(entrada, "v_ndvi.tif", index="ndvi", resolution=5),
                     indice(diez["B08"], diez["B04"]), diez["B08"])
    fila = {}
    for n, (antes, f, nuevo, real, nir) in casos.items():
        comun = suave(antes, f)
        np.savez_compressed(os.path.join(SALIDA, f"verif_{lugar}_{n}.npz"), entrada=antes, comun=comun, florast=nuevo, real=real)
        ok = np.isfinite(real) & np.isfinite(nuevo) & (nir > 0.05)
        ok[:16], ok[-16:], ok[:, :16], ok[:, -16:] = False, False, False, False
        e = lambda x: float(np.sqrt(np.mean((x - real)[ok] ** 2)))  # noqa: E731
        fila[n] = {"error_ampliar": round(e(comun), 4), "error_florast": round(e(nuevo), 4),
                   "cambio_pct": round(100 * (e(nuevo) / e(comun) - 1), 1)}
    return fila


def main():
    os.makedirs(SALIDA, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    m = {"florast": florast.__version__ + " en desarrollo", "limite_mib": LIMITE, "archivos": {}, "comprobacion": {}}
    for lugar, (region, dia) in LUGARES.items():
        f = dict(bbox=region, datetime=f"{dia}T00:00:00Z/{dia}T23:59:59Z")
        base = os.path.join(SALIDA, f"bandas_{lugar}.tif")
        if not os.path.exists(base):
            correr(base, resolution=10, **f)
        for res in (10, 5):
            n = f"indices_{lugar}_{res}m.tif"
            m["archivos"][n] = correr(os.path.join(RES, n), index=["ndvi", "nbr", "ndmi"], resolution=res, **f)
        n = f"color_{lugar}_5m.tif"
        m["archivos"][n] = correr(os.path.join(SALIDA, n), resolution=5, **f)
        m["comprobacion"][lugar] = comprobar(lugar)
    with open(os.path.join(RES, "medicion.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(m, fh, ensure_ascii=False, indent=2)
    print(json.dumps(m["comprobacion"], indent=2))


if __name__ == "__main__":
    main()
