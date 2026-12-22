"""Prepara fotos de dron con árboles ya etiquetados para entrenar un detector con FloRast.

Fuente: OAM-TCD (Restor / ETH Zürich), fotos de OpenAerialMap a 10 cm de todo el mundo. Se usa el
repositorio `restor/tcd`, que solo trae imágenes CC BY 4.0. De cada foto se toma un recorte de 40 × 40 m.

Reglas fijadas ANTES de ver resultados:
- la prueba sale de la división oficial «test»; ningún vuelo está a la vez en entrenamiento y validación;
- el recorte es el que tiene más árboles entre los que no tienen grupos sin separar ni bordes negros;
- mínimo 5 árboles por recorte y máximo 3 recortes por vuelo.

Escribe `salida/datos/`, `salida/config.json` y `resultados/fotos.csv` (origen y licencia de cada foto).
"""

import csv
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pyproj
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
import rasterio

HF = "https://huggingface.co/datasets/restor/tcd/resolve/main/data"
PESOS = "https://huggingface.co/weecology/deepforest-tree/resolve/main/model.safetensors"
CUPO = {"train": 160, "val": 40, "test": 60}
LADO, MIN_ARBOLES, MAX_POR_VUELO = 400, 5, 3
GRUPO, ARBOL = 1, 2  # categorías de OAM-TCD

aqui = Path(__file__).resolve().parent
salida, resultados = aqui / "salida", aqui / "resultados"
datos = salida / "datos"
datos.mkdir(parents=True, exist_ok=True)
resultados.mkdir(exist_ok=True)


def bajar(url, ruta):
    """Baja `url` una sola vez, con reintentos: los archivos pesan cientos de MB."""
    parcial = ruta.with_suffix(".parcial")
    for intento in range(5):
        if ruta.exists():
            break
        try:
            print("bajando", url, flush=True)
            urllib.request.urlretrieve(url, parcial)
            parcial.replace(ruta)
        except OSError as e:
            if intento == 4:
                raise
            print(f"falló ({e}); se reintenta", flush=True)
            time.sleep(20 * (intento + 1))
    return ruta


def mejor_recorte(objetos, img):
    """(columna, fila, árboles) del recorte con más árboles, o None."""
    cajas = np.array([o["bbox"] for o in objetos], float).reshape(-1, 4)
    clase = np.array([o["category_id"] for o in objetos])
    cx, cy = cajas[:, 0] + cajas[:, 2] / 2, cajas[:, 1] + cajas[:, 3] / 2
    mejor = None
    for y in range(24, img.shape[1] - LADO + 1, LADO):
        for x in range(24, img.shape[2] - LADO + 1, LADO):
            dentro = (cx >= x) & (cx < x + LADO) & (cy >= y) & (cy < y + LADO) & (clase == ARBOL)
            toca = ((cajas[:, 0] < x + LADO) & (cajas[:, 0] + cajas[:, 2] > x)
                    & (cajas[:, 1] < y + LADO) & (cajas[:, 1] + cajas[:, 3] > y))
            n = int(dentro.sum())
            if n < MIN_ARBOLES or (toca & (clase == GRUPO)).any() or (mejor and n <= mejor[2]):
                continue
            if (img[:, y:y + LADO, x:x + LADO].max(0) == 0).mean() > 0.01:
                continue
            mejor = (x, y, n, [o for o, t in zip(objetos, toca) if t])
    return mejor


imagenes, filas = [], []
cuenta = dict.fromkeys(CUPO, 0)
por_vuelo = {}


def procesar(parquet, division_de):
    for lote in pq.ParquetFile(parquet).iter_batches(batch_size=8):
        for r in lote.to_pylist():
            vuelo = r["oam_id"]
            div = division_de(vuelo)
            if cuenta[div] >= CUPO[div] or por_vuelo.get(vuelo, 0) >= MAX_POR_VUELO:
                continue
            objetos = json.loads(r["coco_annotations"] or "[]")
            if len(objetos) < MIN_ARBOLES or "NC" in r["license"] or "SA" in r["license"]:
                continue
            with MemoryFile(r["image"]["bytes"]) as m, m.open() as s:
                if s.count < 3 or s.dtypes[0] != "uint8":
                    continue  # hay fotos en blanco y negro; el detector usa color
                img = s.read([1, 2, 3])
            hallado = mejor_recorte(objetos, img)
            if not hallado:
                continue
            x, y, n, objs = hallado
            # A la zona UTM del lugar, para que el tamaño de píxel quede en metros reales.
            b = r["bounds"]
            lon, lat = pyproj.Transformer.from_crs(r["crs"], 4326, always_xy=True).transform(b[0], b[3])
            epsg = (32600 if lat >= 0 else 32700) + int((lon + 180) // 6) % 60 + 1
            e, nn = pyproj.Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
            e, nn = round(e + x * 0.1, 1), round(nn - y * 0.1, 1)
            nombre = f"{div}_{r['image_id']}"
            with rasterio.open(datos / f"{nombre}.tif", "w", driver="GTiff", width=LADO, height=LADO, count=3,
                               dtype="uint8", crs=epsg, transform=from_origin(e, nn, 0.1, 0.1),
                               photometric="RGB", compress="deflate", interleave="pixel") as d:
                d.write(img[:, y:y + LADO, x:x + LADO])
            rasgos = []
            for o in objs:
                for p in o["segmentation"][:1] if isinstance(o["segmentation"], list) else []:
                    pts = [[e + (px - x) * 0.1, nn - (py - y) * 0.1] for px, py in zip(p[::2], p[1::2])]
                    if len(pts) >= 3:
                        rasgos.append({"type": "Feature", "properties": {"tipo": "arbol"},
                                       "geometry": {"type": "Polygon", "coordinates": [pts + pts[:1]]}})
            (datos / f"{nombre}.geojson").write_text(json.dumps({
                "type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": f"EPSG:{epsg}"}},
                "features": rasgos}))
            imagenes.append({"name": nombre, "raster": f"datos/{nombre}.tif", "labels": f"datos/{nombre}.geojson",
                             "split": div})
            filas.append([nombre, n, round(lat, 4), round(lon, 4), r["biome_name"], r["license"], r["meta"]])
            cuenta[div] += 1
            por_vuelo[vuelo] = por_vuelo.get(vuelo, 0) + 1


procesar(bajar(f"{HF}/test-00000-of-00001.parquet", salida / "test.parquet"), lambda v: "test")
for k in range(4):
    if cuenta["train"] >= CUPO["train"] and cuenta["val"] >= CUPO["val"]:
        break
    f = bajar(f"{HF}/train-0000{k}-of-00007.parquet", salida / f"train{k}.parquet")
    # Por vuelo, no por foto: un quinto de los vuelos valida.
    procesar(f, lambda v: "val" if int(v[-6:], 16) % 5 == 0 else "train")
print("recortes:", cuenta, "de", len(por_vuelo), "vuelos;", sum(f[1] for f in filas), "árboles")
if min(cuenta.values()) == 0:
    raise SystemExit("faltan fotos en alguna división")
bajar(PESOS, salida / "deepforest.safetensors")
(salida / "config.json").write_text(json.dumps({"images": imagenes}, indent=2))
with open(resultados / "fotos.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["foto", "arboles", "lat", "lon", "bioma", "licencia", "origen_openaerialmap"])
    w.writerows(filas)
