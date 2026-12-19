"""Crea los datos de ejemplo (sintéticos). No hace falta volver a correrlo.

Necesita GDAL y PDAL, es decir, el Python de QGIS:
  REPO\\tests\\reference\\qgis-python.ps1 crear_datos.py CARPETA_DATOS
"""
import json, os, subprocess, sys, tempfile
import numpy as np
from osgeo import gdal, osr
gdal.UseExceptions()
OUT = sys.argv[1]
X0, Y0, W, H, RES = 300000.0, 6200000.0, 160.0, 120.0, 0.05   # UTM 19S, metros
rng = np.random.default_rng(5)
TREES = [(x, y, r) for x, y, r in zip(rng.uniform(5, 75, 45), rng.uniform(8, 50, 45), rng.uniform(1.5, 3.5, 45))]
HOUSES = [(95, 15, 14, 9, 4.0), (118, 18, 10, 12, 5.5), (138, 14, 12, 8, 3.5), (100, 36, 18, 8, 6.0)]


def ground(x, y):
    return 250 + 0.05 * x + 2.5 * np.sin(x / 28) * np.cos(y / 24)


def tree(x, y):
    h = np.zeros(np.broadcast(x, y).shape)
    for tx, ty, r in TREES:
        d2 = ((x - tx) ** 2 + (y - ty) ** 2) / r ** 2
        h = np.maximum(h, np.where(d2 < 1, 2.2 * r * np.sqrt(np.clip(1 - d2, 0, 1)), 0))
    return h


def house(x, y):
    h = np.zeros(np.broadcast(x, y).shape)
    for hx, hy, w, d, z in HOUSES:
        h[(x >= hx) & (x < hx + w) & (y >= hy) & (y < hy + d)] = z
    return h


def ortho():
    w, h = round(W / RES), round(H / RES)
    y, x = np.mgrid[0:h, 0:w] * RES + RES / 2
    n = rng.normal(0, 7, (h, w))
    rgb = np.stack([112 + n, 138 + n, 70 + n])                                # pasto
    crop = (y > 62) & (x < 90)
    stripe = 22 * np.sin(x * 2 * np.pi / 1.5)
    rgb[:, crop] = (np.stack([120 - stripe, 122 + stripe, 74 + 0 * stripe]) + n)[:, crop]
    crop = (y > 62) & (x > 96)
    rgb[:, crop] = (np.stack([172 + n, 146 + n, 100 + n]))[:, crop]            # suelo
    road = (np.abs(y - 56) < 3) | (np.abs(x - 93) < 2) & (y > 56)
    rgb[:, road] = (150 + n)[road]
    t, hs = tree(x, y), house(x, y)
    rgb[:, t > 0] = (np.stack([40 + 6 * t, 84 + 8 * t, 36 + 4 * t]) + n)[:, t > 0]
    for k, (hx, hy, a, b, _) in enumerate(HOUSES):
        m = (x >= hx) & (x < hx + a) & (y >= hy) & (y < hy + b)
        side = np.where(y < hy + b / 2, 1.1, 0.85)
        rgb[:, m] = (np.array([[176, 82, 62], [128, 132, 140], [186, 98, 70], [150, 70, 60]][k])[:, None, None] * side + n / 2)[:, m]
    sh = np.roll(t + hs, (30, 30), (0, 1)) > 0
    rgb[:, sh & (t + hs == 0)] *= 0.62
    return np.clip(rgb, 1, 255).astype("uint8")


def write_tiles(rgb):
    s = osr.SpatialReference(); s.ImportFromEPSG(32719)
    h, w = rgb.shape[1:]
    tw, th, over = w // 2 + 100, h // 2 + 100, 200
    # Cada tile en un formato distinto, como llegan de distintos programas.
    opts = [["COMPRESS=LZW", "PREDICTOR=2"], [], ["COMPRESS=DEFLATE", "TILED=YES"], ["COMPRESS=LZW", "BLOCKYSIZE=64"]]
    for k in range(4):
        c0, r0 = (k % 2) * (tw - over), (k // 2) * (th - over)
        px = np.concatenate([rgb[:, r0:r0 + th, c0:c0 + tw], np.full((1, th, tw), 255, "uint8")])
        r, c = np.mgrid[0:th, 0:tw]
        e = 30 + 18 * np.sin((r + c) / 60 + k)                   # borde irregular transparente
        px[:, (c < e) | (r < e) | (c >= tw - e) | (r >= th - e)] = 0
        ds = gdal.GetDriverByName("GTiff").Create(f"{OUT}/tiles_dron/tile_{k + 1}.tif", tw, th, 4, gdal.GDT_Byte,
                                                  ["PHOTOMETRIC=RGB", "ALPHA=YES", *opts[k]])
        ds.SetGeoTransform((X0 + c0 * RES, RES, 0, Y0 - r0 * RES, 0, -RES)); ds.SetProjection(s.ExportToWkt())
        ds.WriteArray(px); ds = None


def write_cloud(n=1_200_000):
    x, y = rng.uniform(0, W, n), rng.uniform(0, H, n)
    g, t, hs = ground(x, y), tree(x, y), house(x, y)
    cls = np.where(hs > 0, 6, np.where(t > 0, 5, 2))
    # En el follaje, cerca de 1 de cada 4 pulsos llega al suelo.
    through = (cls == 5) & (rng.random(n) < 0.25)
    z = g + np.where(through, 0, t * np.where(cls == 5, rng.uniform(0.75, 1, n), 1) + hs) + rng.normal(0, 0.02, n)
    cls = np.where(through, 2, cls)
    noise = rng.random(n) < 2e-5
    z, cls = np.where(noise, g + 80, z), np.where(noise, 7, cls)
    inten = np.select([cls == 2, cls == 5, cls == 6], [300, 180, 500], 50) + rng.integers(0, 60, n)
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, "p.csv")
        np.savetxt(f, np.column_stack([X0 + x, Y0 - y, z, cls, inten]), fmt="%.3f,%.3f,%.3f,%d,%d",
                   header="X,Y,Z,Classification,Intensity", comments="")
        pipe = [{"type": "readers.text", "filename": f}, {"type": "writers.las", "filename": f"{OUT}/nube_lidar.laz",
                "minor_version": 4, "dataformat_id": 6, "a_srs": "EPSG:32719", "compression": "laszip", "scale_x": 0.001,
                "scale_y": 0.001, "scale_z": 0.001, "offset_x": X0, "offset_y": Y0 - H, "offset_z": 0}]
        pdal = os.path.join(os.environ["PATH"].split(";")[0], "pdal.exe")
        subprocess.run([pdal, "pipeline", "--stdin"], input=json.dumps(pipe), text=True, check=True)


def write_parcels():
    boxes = {"bosque": (3, 5, 80, 51), "casas": (91, 10, 155, 48), "cultivo": (4, 64, 88, 116), "suelo": (98, 64, 156, 116)}
    feats = [{"type": "Feature", "properties": {"nombre": n}, "geometry": {"type": "Polygon", "coordinates": [[
        [X0 + a, Y0 - b], [X0 + c, Y0 - b], [X0 + c, Y0 - d], [X0 + a, Y0 - d], [X0 + a, Y0 - b]]]}}
        for n, (a, b, c, d) in boxes.items()]
    json.dump({"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32719"}},
               "features": feats}, open(f"{OUT}/zonas.geojson", "w", encoding="utf-8"), indent=1)


write_tiles(ortho()); write_cloud(); write_parcels()
