"""Prueba 02: NBR, NDMI y NDVI en alta resolución con FloRast, sobre escenas reales de Sentinel-2.

    python calcular.py          (necesita internet la primera vez)
    python graficar.py          (crea las imágenes de resultados/)

Escribe los índices en resultados/ (se abren en QGIS) y la medición en resultados/medicion.json.
"""
import json
import os
import sys

import numpy as np
import rasterio
from rasterio.transform import from_origin

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "libreria"))  # versión en desarrollo, con `index`
import florast  # noqa: E402

SALIDA, RES = os.path.join(AQUI, "salida"), os.path.join(AQUI, "resultados")
LIMITE = 256  # MiB de RAM que puede usar FloRast
ORDEN = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12"]
DIEZ = ["B02", "B03", "B04", "B08"]

# nombre: (región completa, región del NDVI a 2,5 m o None, día de la escena)
LUGARES = {
    "vina": ((-71.56, -33.10, -71.42, -33.00), None, "2024-03-08"),
    "ohiggins": ((-71.10, -34.45, -71.03, -34.39), (-71.085, -34.433, -71.063, -34.415), "2026-02-16"),
    "santiago": ((-70.66, -33.46, -70.60, -33.41), (-70.650, -33.449, -70.628, -33.431), "2026-02-06"),
}


def correr(ruta, **opciones):
    motor = florast.Engine(memory_mib=LIMITE)
    job = florast.super_resolve(ruta, engine=motor, **opciones)
    r = job.result()
    info = job.report()
    mib = motor.memory_peak / 2**20
    print(f"{os.path.basename(ruta)}: {r['elapsed']:.1f} s, {mib:.0f} de {LIMITE} MiB, "
          f"{info['width']} x {info['height']} píxeles de {info['pixel_size']} m")
    return {"escena": info["scene"], "segundos": round(r["elapsed"], 1), "mib": round(mib),
            "ancho": info["width"], "alto": info["height"], "pixel_m": info["pixel_size"]}


def bandas(lugar):
    """Reflectancia de las diez bandas a 10 m: {banda: matriz}, y su georreferencia."""
    with rasterio.open(os.path.join(SALIDA, f"bandas_{lugar}.tif")) as d:
        return {n: d.read(i + 1) * d.scales[i] + d.offsets[i] for i, n in enumerate(ORDEN)}, d.transform


def promedio(a, f):
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    return a[:h, :w].reshape(h // f, f, w // f, f).mean((1, 3))


def indice(a, b):
    """(a - b) / (a + b), con las reflectancias negativas en 0."""
    a, b = np.maximum(a, 0), np.maximum(b, 0)
    with np.errstate(all="ignore"):
        return (a - b) / (a + b)


def originales(refl):
    """Las bandas como las entrega Sentinel-2: las de 20 m son el promedio de 2 x 2 del resultado
    (FloRast conserva el valor de cada píxel original)."""
    return {n: a if n in DIEZ else promedio(a, 2) for n, a in refl.items()}


def suave(a, f):
    """Interpolación cúbica (Catmull-Rom): la forma habitual de ampliar."""
    def eje(a):
        n = a.shape[0]
        x = (np.arange(n * f) + 0.5) / f - 0.5
        k = np.floor(x).astype(int)
        t = (x - k)[:, None]
        p = [((2 - t) * t - 1) * t / 2, ((3 * t - 5) * t * t + 2) / 2,
             ((4 - 3 * t) * t + 1) * t / 2, (t - 1) * t * t / 2]
        return sum(pi * a[np.clip(k + i - 1, 0, n - 1)] for i, pi in enumerate(p))
    return eje(eje(a).T).T


def verificar(lugar):
    """Se empeora la imagen a propósito, FloRast la reconstruye y se compara con la real.

    La red espera píxeles de 10 y 20 m: los archivos empeorados se escriben con ese tamaño."""
    real = originales(bandas(lugar)[0])
    alto, ancho = (n // 16 * 16 for n in real["B04"].shape)
    real = {n: a[:alto, :ancho] if n in DIEZ else a[:alto // 2, :ancho // 2] for n, a in real.items()}

    def reconstruir(entrada, nombre, **opciones):
        archivos = {}
        for n, a in entrada.items():
            archivos[n] = os.path.join(SALIDA, f"peor_{n}.tif")
            px = 10 if n in DIEZ else 20
            with rasterio.open(archivos[n], "w", driver="GTiff", width=a.shape[1], height=a.shape[0],
                               count=1, dtype="float32", crs="EPSG:32719",
                               transform=from_origin(3e5, 62e5, px, px), tiled=True) as d:
                d.write(a.astype("float32"), 1)
        ruta = os.path.join(SALIDA, nombre)
        correr(ruta, bands=archivos, **opciones)
        with rasterio.open(ruta) as d:
            return d.read(1)

    casos = {}
    # NBR: entra a 40 m, sale a 20 m; la verdad es el NBR real de 20 m.
    guia = {n: promedio(real[n], 2) for n in DIEZ}
    peor = {n: promedio(real[n], 2) for n in ORDEN if n not in DIEZ}
    casos["nbr"] = (indice(promedio(guia["B08"], 2), peor["B12"]),
                    reconstruir(guia | peor, "v_nbr.tif", index="nbr"),
                    indice(guia["B08"], real["B12"]), 2)
    # NDVI: entra a 40 m, sale a 10 m; la verdad es el NDVI real de 10 m.
    peor = {n: promedio(real[n], 4) for n in DIEZ}
    casos["ndvi"] = (indice(peor["B08"], peor["B04"]),
                     reconstruir(peor, "v_ndvi.tif", index="ndvi"),
                     indice(real["B08"], real["B04"]), 4)
    fila = {}
    for n, (entrada, florast_, verdad, f) in casos.items():
        ampliado = suave(np.nan_to_num(entrada), f)
        np.savez_compressed(os.path.join(SALIDA, f"verif_{lugar}_{n}.npz"), entrada=entrada,
                            ampliado=ampliado, florast=florast_, real=verdad)
        ok = np.isfinite(verdad) & np.isfinite(florast_)
        # Fuera el agua: con reflectancia casi 0 el índice es solo ruido.
        nir = guia["B08"] if f == 2 else real["B08"]
        ok &= nir > 0.05
        ok[:16], ok[-16:], ok[:, :16], ok[:, -16:] = False, False, False, False
        rmse = lambda x: float(np.sqrt(np.mean((x - verdad)[ok] ** 2)))  # noqa: E731
        a, b = rmse(ampliado), rmse(florast_)
        fila[n] = {"error_ampliar": round(a, 4), "error_florast": round(b, 4),
                   "cambio_pct": round(100 * (b / a - 1), 1)}
    return fila


def main():
    os.makedirs(SALIDA, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    medicion = {"florast": florast.__version__ + " en desarrollo", "limite_mib": LIMITE,
                "archivos": {}, "verificacion": {}}
    for lugar, (region, detalle, dia) in LUGARES.items():
        fecha = f"{dia}T00:00:00Z/{dia}T23:59:59Z"
        base = os.path.join(SALIDA, f"bandas_{lugar}.tif")
        if not os.path.exists(base):
            correr(base, resolution=10, bbox=region, datetime=fecha)
        if lugar == "vina":
            n = "nbr_ndmi_vina_10m.tif"
            medicion["archivos"][n] = correr(os.path.join(RES, n), index=["nbr", "ndmi"],
                                             bbox=region, datetime=fecha)
        if detalle:
            n = f"ndvi_{lugar}_2m5.tif"
            medicion["archivos"][n] = correr(os.path.join(RES, n), index="ndvi", bbox=detalle,
                                             datetime=fecha)
        medicion["verificacion"][lugar] = verificar(lugar)
    with open(os.path.join(RES, "medicion.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(medicion, f, ensure_ascii=False, indent=2)
    print(json.dumps(medicion["verificacion"], indent=2))


if __name__ == "__main__":
    main()
