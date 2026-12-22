"""Compara FloRast (Rust) con DeepForest (Python) y ambos con la verdad.

Lee `salida/resultado/{detecciones,verdad,metricas}.json` y
`salida/deepforest.json`; escribe `resultados/comparacion.json` y figuras.
"""

import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio

aqui = Path(__file__).resolve().parent
sal = aqui / "salida"
res = aqui / "resultados"
res.mkdir(exist_ok=True)
ver_dir = aqui.parents[1] / "resultados" / "deteccion_arboles"
ver_dir.mkdir(parents=True, exist_ok=True)
cfg = json.loads((sal / "config.json").read_text())
fr = json.loads((sal / "resultado" / "detecciones.json").read_text())
ver = json.loads((sal / "resultado" / "verdad.json").read_text())
met = json.loads((sal / "resultado" / "metricas.json").read_text())
df = json.loads((sal / "deepforest.json").read_text())


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def emparejar(pred, truth, umbral):
    """Voraz por puntaje, uno a uno (igual que match_boxes de FloRast)."""
    usados, pares = set(), []
    for p in sorted(pred, key=lambda p: -p[4] if len(p) > 4 else 0):
        mejor = max(((j, iou(p, t)) for j, t in enumerate(truth) if j not in usados),
                    key=lambda x: x[1], default=None)
        if mejor and mejor[1] >= umbral:
            usados.add(mejor[0])
            pares.append((p, truth[mejor[0]], mejor[1]))
    return pares


tot = {"florast": [0, 0, 0], "deepforest": [0, 0, 0]}
acuerdo = {"florast": 0, "deepforest": 0, "pares": 0, "dif_coord_max": 0.0,
           "dif_coord_media": 0.0, "dif_puntaje_max": 0.0}
dif = []
pares_detalle = []
for name in ver:
    t, a, b = ver[name], fr[name], df["cajas"][name]
    for k, pred in (("florast", a), ("deepforest", b)):
        tp = len(emparejar(pred, t, cfg["iou"]))
        tot[k][0] += tp
        tot[k][1] += len(pred) - tp
        tot[k][2] += len(t) - tp
    acuerdo["florast"] += len(a)
    acuerdo["deepforest"] += len(b)
    for p, q, _ in emparejar(a, b, 0.5):
        acuerdo["pares"] += 1
        d = [abs(p[i] - q[i]) for i in range(4)]
        dif.extend(d)
        acuerdo["dif_coord_max"] = max(acuerdo["dif_coord_max"], max(d))
        acuerdo["dif_puntaje_max"] = max(acuerdo["dif_puntaje_max"], abs(p[4] - q[4]))
        pares_detalle.append({"imagen": name, "florast": p, "deepforest": q,
                              "dif_coord": max(d), "dif_puntaje": abs(p[4] - q[4])})
acuerdo["dif_coord_media"] = float(np.mean(dif)) if dif else None
acuerdo["pares_casi_exactos"] = sum(1 for x in pares_detalle
                                    if x["dif_coord"] < 0.5 and x["dif_puntaje"] < 0.01)
acuerdo["pares_mas_distintos"] = sorted(pares_detalle, key=lambda x: -x["dif_puntaje"])[:10]
# Primeras cajas de cada imagen, para comparar a ojo.
acuerdo["muestra"] = {n: {"florast": sorted(fr[n], key=lambda c: -c[4])[:3],
                          "deepforest": sorted(df["cajas"][n], key=lambda c: -c[4])[:3]}
                      for n in list(ver)[:3]}


def pr(v):
    tp, fp, fn = v
    return {"aciertos": tp, "falsos_pos": fp, "omitidos": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "exhaustividad": tp / (tp + fn) if tp + fn else None}


comp = {"iou_verdad": cfg["iou"], "florast": pr(tot["florast"]),
        "deepforest": pr(tot["deepforest"]), "acuerdo_florast_deepforest": acuerdo,
        "deepforest_info": df["info"],
        "segundos_florast": met["seconds_total"],
        "segundos_deepforest": sum(df["segundos"].values()),
        "rss_pico_florast_mib": met["rss_peak_mib"],
        "presupuesto_pico_florast_mib": met["budget_peak_mib"]}
(res / "comparacion.json").write_text(json.dumps(comp, indent=2, ensure_ascii=False))
shutil.copy(sal / "resultado" / "metricas.json", res / "metricas_florast.json")
print(json.dumps(comp, indent=2, ensure_ascii=False))

# Figuras: imágenes de prueba de la 04 (bosques distintos).
k = 1
for im in cfg["images"]:
    if im["split"] != "test":
        continue
    with rasterio.open(im["raster"]) as r:
        rgb = np.moveaxis(r.read([1, 2, 3]), 0, -1)
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.6))
    for a, (titulo, cajas, color) in zip(ax, (
            (f"FloRast (Rust) · {len(fr[im['name']])} árboles", fr[im["name"]], "red"),
            (f"DeepForest (Python) · {len(df['cajas'][im['name']])} árboles",
             df["cajas"][im["name"]], "deepskyblue"))):
        a.imshow(rgb)
        for t in ver[im["name"]]:
            a.add_patch(plt.Rectangle((t[0], t[1]), t[2] - t[0], t[3] - t[1], fill=False,
                                      ec="yellow", lw=1.2, ls="--"))
        for c in cajas:
            a.add_patch(plt.Rectangle((c[0], c[1]), c[2] - c[0], c[3] - c[1], fill=False,
                                      ec=color, lw=1.4))
        a.set_title(titulo, fontsize=10)
        a.axis("off")
    fig.suptitle(f"{im['name']} · amarillo punteado = copas delineadas a mano")
    plt.tight_layout()
    plt.savefig(res / f"{k}_{im['name']}.png", dpi=100)
    plt.close()
    shutil.copy(res / f"{k}_{im['name']}.png", ver_dir)
    k += 1
