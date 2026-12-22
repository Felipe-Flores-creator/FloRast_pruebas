"""Baja el subconjunto de NeonTreeEvaluation con copas delineadas a mano y lo deja listo para FloRast.

Fuente: Zenodo 15420565 (CC-BY-4.0), 18 ortofotos RGB de 10 cm de 12 bosques de EE. UU., 592 árboles.
Las delineaciones vienen en shapefile; FloRast lee GeoJSON, así que se convierten aquí (lector propio de
shapefile de polígonos, sin dependencias). Escribe `salida/datos/` y `salida/config.json`.

La división se fija ANTES de ver resultados y es por bosque (nunca un mismo bosque en entrenamiento y prueba):
- prueba: TEAK (Sierra Nevada, coníferas), DSNY (Florida), BART (New Hampshire, latifoliadas)
- validación: OSBS (Florida)
- entrenamiento: el resto.
"""

import hashlib
import io
import json
import re
import struct
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://zenodo.org/api/records/15420565/files/NeonSubset.zip/content"
SIZE = 11876042
TEST = {"TEAK", "DSNY", "BART"}
VAL = {"OSBS"}

aqui = Path(__file__).resolve().parent
salida = aqui / "salida"
datos = salida / "datos"
datos.mkdir(parents=True, exist_ok=True)
zip_path = salida / "NeonSubset.zip"
if not zip_path.exists():
    print("bajando", URL)
    urllib.request.urlretrieve(URL, zip_path)
if zip_path.stat().st_size != SIZE:
    sys.exit(f"tamaño inesperado de {zip_path} ({zip_path.stat().st_size} bytes)")
print("sha256", hashlib.sha256(zip_path.read_bytes()).hexdigest())


def leer_poligonos(shp: bytes):
    """Polígonos (tipo 5) de un .shp: lista de anillos por registro."""
    if struct.unpack(">i", shp[:4])[0] != 9994 or struct.unpack("<i", shp[32:36])[0] != 5:
        raise ValueError("no es un shapefile de polígonos")
    pos, out = 100, []
    while pos + 8 <= len(shp):
        largo = struct.unpack(">i", shp[pos + 4:pos + 8])[0] * 2
        r = shp[pos + 8:pos + 8 + largo]
        pos += 8 + largo
        if struct.unpack("<i", r[:4])[0] != 5:
            continue
        n_partes, n_pts = struct.unpack("<2i", r[36:44])
        partes = list(struct.unpack(f"<{n_partes}i", r[44:44 + 4 * n_partes])) + [n_pts]
        base = 44 + 4 * n_partes
        pts = struct.unpack(f"<{2 * n_pts}d", r[base:base + 16 * n_pts])
        anillos = [[[pts[2 * i], pts[2 * i + 1]] for i in range(partes[k], partes[k + 1])]
                   for k in range(n_partes)]
        out.append(anillos)
    return out


def epsg(prj: str) -> int:
    m = re.search(r"UTM_Zone_(\d+)([NS])", prj)
    if not m and prj.lstrip().startswith('GEOGCS["GCS_WGS_1984"'):
        return 4326
    if not m:
        raise ValueError(f"CRS no reconocido: {prj[:80]}")
    return (32600 if m.group(2) == "N" else 32700) + int(m.group(1))


def epsg_tif(tif: bytes) -> int:
    """EPSG proyectado (GeoKey 3072) de un GeoTIFF."""
    bo = "<" if tif[:2] == b"II" else ">"
    off = struct.unpack(bo + "I", tif[4:8])[0]
    for i in range(struct.unpack(bo + "H", tif[off:off + 2])[0]):
        e = tif[off + 2 + 12 * i:off + 14 + 12 * i]
        tag, _, cnt = struct.unpack(bo + "HHI", e[:8])
        if tag == 34735:
            p = struct.unpack(bo + "I", e[8:12])[0]
            gk = struct.unpack(bo + "H" * cnt, tif[p:p + 2 * cnt])
            keys = {gk[4 + 4 * k]: gk[7 + 4 * k] for k in range(gk[3])}
            return keys[3072]
    raise ValueError("GeoTIFF sin GeoKeys")


def sitio(nombre: str) -> str:
    partes = nombre.split("_")
    return partes[1] if partes[0].isdigit() else partes[0]


z = zipfile.ZipFile(zip_path)
imagenes = []
for n in sorted(z.namelist()):
    m = re.match(r"data/RGB/(.+)\.tif$", n)
    if not m:
        continue
    nombre = m.group(1)
    base = f"data/Annotations/Polygons/{nombre}/{nombre}"
    if f"{base}.shp" not in z.namelist():
        print("sin delineaciones:", nombre)
        continue
    tif = z.read(n)
    (datos / f"{nombre}.tif").write_bytes(tif)
    anillos = leer_poligonos(z.read(f"{base}.shp"))
    crs = epsg(z.read(f"{base}.prj").decode("utf-8", "replace"))
    crs_img = epsg_tif(tif)
    if crs != crs_img:
        # En BART, BONA_005 y SERC las copas se guardaron en la zona UTM 11 (a 40-60° de su
        # meridiano real) y en ABBY_076 en grados. Se llevan al CRS de la imagen con pyproj, que es
        # la referencia; así la prueba mide la red y no la reproyección extrema.
        import pyproj

        t = pyproj.Transformer.from_crs(crs, crs_img, always_xy=True)
        anillos = [[[list(t.transform(x, y)) for x, y in r] for r in a] for a in anillos]
        print(f"  {nombre}: etiquetas de EPSG:{crs} llevadas a EPSG:{crs_img}")
        crs = crs_img
    geo = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": f"EPSG:{crs}"}},
        "features": [{"type": "Feature", "properties": {"copa": 1},
                      "geometry": {"type": "Polygon", "coordinates": a}} for a in anillos],
    }
    (datos / f"{nombre}.geojson").write_text(json.dumps(geo))
    s = sitio(nombre)
    division = "test" if s in TEST else "val" if s in VAL else "train"
    imagenes.append({"name": nombre, "raster": f"datos/{nombre}.tif",
                     "labels": f"datos/{nombre}.geojson", "split": division})
    print(f"{nombre:45s} {s:5s} {division:5s} {len(anillos):4d} registros "
          f"{sum(len(a) for a in anillos):4d} anillos  EPSG:{crs}")

config = {
    "images": imagenes,
    "out": "resultado",
    "chip": 128,
    "stride": 64,
    # v2: U-Net con encoder ResNet-18 preentrenado en ImageNet (torchvision,
    # BSD-3-Clause), decaimiento coseno y la mejor época según validación.
    # v1 (U-Net simple base 16, 40 épocas, lr 0.002) dio IoU de copa 0,45.
    "arch": "resunet",
    "resnet": 18,
    "pretrained": "resnet18.safetensors",
    "epochs": 25,
    "batch": 8,
    "lr": 0.0005,
    "cosine": True,
    "keep_best": True,
    "seed": 2026,
    "memory_mib": 3072,
    "positive_weight": 1.0,
}
(salida / "config.json").write_text(json.dumps(config, indent=2))
print(len(imagenes), "imágenes; config en", salida / "config.json")
