"""Baja lo necesario para mapear el incendio de Penco (enero de 2026) y lo deja listo para FloRast.

- Imágenes: Sentinel-2 L2A del 28-12-2025 (antes) y del 22-01-2026 (después), 20 m, desde el catálogo
  abierto Earth Search. Solo se lee el recorte necesario de cada archivo.
- Etiquetas: área quemada de Copernicus EMS, activación EMSR859, delineada sobre esa misma imagen del 22 de enero.

La división se fijó ANTES de ver resultados: se entrena con el incendio del este (zona 03) y se prueba
en Penco y Concepción (zona 04), que la red no ve nunca. Lo que cae fuera de la zona que revisó Copernicus
queda como «sin dato». Escribe `salida/datos/` y `salida/config.json`.

Uso: python preparar.py [03 | 04]
"""

import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pyproj
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.windows import from_bounds

S2 = "https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a/18/H"
EMS = "https://rapidmapping.emergency.copernicus.eu/backend/EMSR859"
BANDAS = ["B04", "B08", "B12"]  # rojo, infrarrojo cercano, infrarrojo de onda corta
RES = 20
EPSG = 32718
# zona -> tesela Sentinel-2, versión del producto y pasadas (la del 22 de enero viene en dos partes)
ZONAS = {
    "03": ("YE", "v2"),
    "04": ("XE", "v1"),
}
ANTES = ["2025/12/S2B_T18H{t}_20251228T144314_L2A"]
DESPUES = ["2026/1/S2C_T18H{t}_20260122T145302_L2A", "2026/1/S2C_T18H{t}_20260122T144035_L2A"]
# La zona 03 se corta de norte a sur en franjas; una valida y las otras entrenan.
FRANJAS, VALIDA = 5, 0

aqui = Path(__file__).resolve().parent
salida = aqui / "salida"
datos = salida / "datos"
datos.mkdir(parents=True, exist_ok=True)
a_utm = pyproj.Transformer.from_crs(4326, EPSG, always_xy=True)


def proyectar(coords):
    if isinstance(coords[0], (int, float)):
        return list(a_utm.transform(coords[0], coords[1]))
    return [proyectar(c) for c in coords]


def puntos(coords):
    return [coords] if isinstance(coords[0], (int, float)) else [p for c in coords for p in puntos(c)]


def poligonos(zona, version, capa):
    """Geometrías de una capa de Copernicus, en UTM. El zip se guarda para no repetir la descarga."""
    f = salida / f"EMSR859_AOI{zona}.zip"
    if not f.exists():
        nombre = f"EMSR859_AOI{zona}_DEL_MONIT01"
        with urllib.request.urlopen(f"{EMS}/AOI{zona}/DEL_MONIT01/{nombre}_{version}.zip", timeout=120) as r:
            f.write_bytes(r.read())
    z = zipfile.ZipFile(io.BytesIO(f.read_bytes()))
    n = next(n for n in z.namelist() if n.endswith(".json") and f"_{capa}_" in n)
    fs = json.loads(z.read(n))["features"]
    return [{"type": g["type"], "coordinates": proyectar(g["coordinates"])}
            for g in (x["geometry"] for x in fs) if g]


def leer(escenas, tesela, banda, caja, forma):
    """Banda recortada a `caja`, a 20 m; los huecos de una escena se llenan con la siguiente."""
    out = np.zeros(forma, "uint16")
    for e in escenas:
        with rasterio.open(f"{S2}/{tesela}/{e.format(t=tesela)}/{banda}.tif") as s:
            v = s.read(1, window=from_bounds(*caja, s.transform), out_shape=forma, boundless=True,
                       fill_value=0, resampling=Resampling.nearest if banda == "SCL" else Resampling.average)
        out = np.where(out == 0, v, out)
    return out


def guardar(ruta, capas, tr, nodata=0, dtype="uint16"):
    with rasterio.open(ruta, "w", driver="GTiff", width=capas.shape[2], height=capas.shape[1], count=len(capas),
                       dtype=dtype, crs=EPSG, transform=tr, nodata=nodata, tiled=True, blockxsize=256,
                       blockysize=256, compress="deflate", interleave="pixel") as d:
        d.write(capas)


def geojson(ruta, geoms):
    ruta.write_text(json.dumps({
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": f"EPSG:{EPSG}"}},
        "features": [{"type": "Feature", "properties": {"tipo": "quemado"}, "geometry": g} for g in geoms]}))


imagenes = []
for zona in sys.argv[1:] or ZONAS:
    tesela, version = ZONAS[zona]
    revisada = poligonos(zona, version, "areaOfInterestA")
    quemado = poligonos(zona, version, "observedEventA")
    xy = np.array([p for g in revisada for p in puntos(g["coordinates"])])
    # Recorte a la parte de la zona que cabe en la tesela, alineado a su cuadrícula de 20 m.
    with rasterio.open(f"{S2}/{tesela}/{ANTES[0].format(t=tesela)}/B12.tif") as s:
        b = s.bounds
    x0, y0 = np.floor(np.maximum(xy.min(0), [b.left, b.bottom]) / RES) * RES
    x1, y1 = np.ceil(np.minimum(xy.max(0), [b.right, b.top]) / RES) * RES
    caja, forma = (x0, y0, x1, y1), (int((y1 - y0) / RES), int((x1 - x0) / RES))
    tr = from_origin(x0, y1, RES, RES)
    capas = np.stack([leer(e, tesela, b, caja, forma) for e in (ANTES, DESPUES) for b in BANDAS])
    dentro = rasterize(revisada, out_shape=forma, transform=tr, dtype="uint8") == 1
    capas[:, ~dentro | (capas == 0).any(0)] = 0
    verdad = rasterize(quemado, out_shape=forma, transform=tr, dtype="uint8")
    ok = capas[0] > 0
    print(f"zona {zona}: {forma[1]}×{forma[0]} px, con dato {ok.mean():.0%}, "
          f"quemado según Copernicus {(verdad[ok] == 1).sum() * RES**2 / 1e4:.0f} ha", flush=True)
    color = np.stack([leer(DESPUES, tesela, b, caja, forma) for b in ("B04", "B03", "B02")])
    guardar(datos / f"color_{zona}.tif", color, tr)
    guardar(datos / f"verdad_{zona}.tif", verdad[None], tr, nodata=None, dtype="uint8")
    geojson(datos / f"quemado_{zona}.geojson", quemado)
    if zona == "04":
        partes = [("penco", slice(None), "test")]
    else:
        c = np.linspace(0, forma[0], FRANJAS + 1).astype(int)
        partes = [(f"este_{i}", slice(c[i], c[i + 1]), "val" if i == VALIDA else "train")
                  for i in range(FRANJAS)]
    for nombre, filas, division in partes:
        r0 = filas.start or 0
        guardar(datos / f"{nombre}.tif", capas[:, filas], tr * tr.translation(0, r0))
        n = int((verdad[filas][ok[filas]] == 1).sum())
        print(f"  {nombre:8s} {division:5s} {n * RES**2 / 1e4:7.0f} ha quemadas")
        imagenes.append({"name": nombre, "raster": f"datos/{nombre}.tif", "labels": f"datos/quemado_{zona}.geojson",
                         "split": division})
(salida / "config.json").write_text(json.dumps({"images": imagenes, "bands": BANDAS}, indent=2))
