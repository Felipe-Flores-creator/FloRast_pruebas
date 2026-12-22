"""Corre el DeepForest original (Python, PyTorch) sobre las mismas imágenes.

Escribe `salida/deepforest.json`: versión, la configuración que usa de verdad
(umbral, NMS, redimensionado y normalización de torchvision) y las cajas por
imagen. Corre en CI.
"""

import json
import time
from pathlib import Path

import numpy as np
import rasterio
import deepforest
from deepforest import main

aqui = Path(__file__).resolve().parent
cfg = json.loads((aqui / "salida" / "config.json").read_text())

m = main.deepforest()
m.load_model(model_name="weecology/deepforest-tree", revision="main")
m.model.eval()
t = m.model.transform
info = {
    "deepforest_version": deepforest.__version__,
    "score_thresh": float(m.model.score_thresh),
    "nms_thresh": float(m.model.nms_thresh),
    "detections_per_img": int(m.model.detections_per_img),
    "topk_candidates": int(m.model.topk_candidates),
    "min_size": list(t.min_size), "max_size": int(t.max_size),
    "image_mean": list(t.image_mean), "image_std": list(t.image_std),
    "config_score_thresh": m.config.get("score_thresh") if hasattr(m.config, "get") else None,
    "config_nms_thresh": m.config.get("nms_thresh") if hasattr(m.config, "get") else None,
}
print(json.dumps(info, indent=2))

cajas, segundos = {}, {}
for im in cfg["images"]:
    with rasterio.open(im["raster"]) as r:
        arr = np.moveaxis(r.read([1, 2, 3]), 0, -1).astype("uint8")
    t0 = time.time()
    df = m.predict_image(image=arr)
    segundos[im["name"]] = time.time() - t0
    cajas[im["name"]] = [] if df is None else [
        [float(a.xmin), float(a.ymin), float(a.xmax), float(a.ymax), float(a.score)]
        for a in df.itertuples()]
    print(f"{im['name']:40} {len(cajas[im['name']]):3d} cajas  {segundos[im['name']]:.1f} s")
(aqui / "salida" / "deepforest.json").write_text(
    json.dumps({"info": info, "cajas": cajas, "segundos": segundos}))
