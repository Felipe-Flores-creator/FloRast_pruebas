"""Figuras de la prueba 04 a partir de `salida/resultado/` (lo que escribe train_segmenter de FloRast).

Escribe en `resultados/`: una figura por imagen de prueba (foto, verdad, U-Net, ExG), la curva de
entrenamiento y copia `metricas.json` y `epocas.jsonl`.
"""

import json
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import rasterio
from rasterio.features import rasterize

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

aqui = Path(__file__).resolve().parent
sys.path.insert(0, str(aqui.parent))
from dibujar import segmentacion  # noqa: E402

ver = aqui.parents[1] / "resultados" / "segmentacion_copas"
ver.mkdir(parents=True, exist_ok=True)
sal = aqui / "salida"
res_in = sal / "resultado"
res = aqui / "resultados"
res.mkdir(exist_ok=True)
cfg = json.loads((sal / "config.json").read_text())
m = json.loads((res_in / "metricas.json").read_text())
for f in ("metricas.json", "epocas.jsonl"):
    shutil.copy(res_in / f, res / f)

# Curva de entrenamiento.
ep = [json.loads(l) for l in (res_in / "epocas.jsonl").read_text().splitlines() if l.strip()]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ax[0].plot([e["epoch"] for e in ep], [e["train_loss"] for e in ep])
ax[0].set_title("Pérdida de entrenamiento")
ax[0].set_xlabel("época")
ax[1].plot([e["epoch"] for e in ep], [e["val"][1]["iou"] if e["val"] else None for e in ep])
if m.get("best_epoch"):
    ax[1].axvline(m["best_epoch"], color="gray", ls="--", lw=1, label=f"modelo elegido (época {m['best_epoch']})")
    ax[1].legend(fontsize=8)
ax[1].set_title("IoU de copa en validación (OSBS)")
ax[1].set_xlabel("época")
plt.tight_layout()
plt.savefig(res / "0_entrenamiento.png", dpi=110)
plt.close()

thr = m["exg_threshold"]
k = 1
for im in cfg["images"]:
    if im["split"] != "test":
        continue
    with rasterio.open(sal / im["raster"]) as s:
        rgb = s.read().transpose(1, 2, 0)
        tr, shape = s.transform, (s.height, s.width)
    geo = json.loads((sal / im["labels"]).read_text())
    verdad = rasterize([(f["geometry"], 1) for f in geo["features"]], out_shape=shape,
                       transform=tr, fill=0, dtype="uint8")
    with rasterio.open(res_in / f"{im['name']}_unet.tif") as s:
        unet = s.read(1)
    x = rgb.astype("float32")
    suma = x.sum(axis=2)
    exg = np.where(suma > 0, (2 * x[..., 1] - x[..., 0] - x[..., 2]) / np.maximum(suma, 1), -1)
    pi = next(p for p in m["per_image"] if p["name"] == im["name"])
    fig, axs = plt.subplots(1, 4, figsize=(16, 4.4))
    for a, (t, img) in zip(axs, [("Foto (10 cm)", rgb), ("Copas delineadas a mano", verdad),
                                 (f"FloRast {'U-Net ResNet-18' if 'ResNet' in m.get('arch', '') else 'U-Net'} · IoU {pi['unet'][1]['iou'] or 0:.2f}", unet == 1),
                                 (f"Verdor ExG · IoU {pi['exg'][1]['iou'] or 0:.2f}", exg > thr)]):
        a.imshow(img if img.ndim == 3 else img, cmap=None if img.ndim == 3 else "Greens")
        a.set_title(t, fontsize=10)
        a.axis("off")
    fig.suptitle(f"{im['name']} (bosque no visto en el entrenamiento)")
    plt.tight_layout()
    plt.savefig(res / f"{k}_{im['name']}.png", dpi=90)
    plt.close()
    segmentacion(rgb, verdad == 1, unet == 1, f"{im['name']} · bosque que la red no vio al entrenar",
                 pi["unet"][1]["iou"] or 0, ver / f"{k}_{im['name']}.png")
    k += 1
print("figuras en", res)
