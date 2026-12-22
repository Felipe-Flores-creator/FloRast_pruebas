"""Láminas de la prueba 06: la foto, el detector original y el entrenado, con los árboles reales."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import rasterio  # noqa: E402

IOU = 0.5
aqui = Path(__file__).resolve().parent
salida = aqui / "salida"
ver = aqui.parents[1] / "resultados" / "detector_entrenado"
ver.mkdir(parents=True, exist_ok=True)
cfg = json.loads((salida / "config.json").read_text())


def cajas(ruta, tr, lado):
    """Cajas en píxeles, recortadas a la foto, de mayor a menor puntaje."""
    out = []
    for f in json.loads(Path(ruta).read_text(encoding="utf-8"))["features"]:
        p = [~tr * tuple(q[:2]) for q in f["geometry"]["coordinates"][0]]
        x, y = [q[0] for q in p], [q[1] for q in p]
        entera = (max(x) - min(x)) * (max(y) - min(y))
        c = [max(min(x), 0), max(min(y), 0), min(max(x), lado), min(max(y), lado)]
        # Como al entrenar: un árbol cortado cuenta si se ve al menos el 30 %.
        if c[2] > c[0] and c[3] > c[1] and (c[2] - c[0]) * (c[3] - c[1]) >= 0.3 * entera:
            out.append((f["properties"].get("score", 1.0), c))
    return [c for _, c in sorted(out, key=lambda t: -t[0])]


def iou(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    area = lambda c: (c[2] - c[0]) * (c[3] - c[1])  # noqa: E731
    return w * h / (area(a) + area(b) - w * h)


def aciertos(pred, real):
    libres, ok = list(range(len(real))), []
    for p in pred:
        k = max(libres, key=lambda j: iou(p, real[j]), default=None)
        ok.append(k is not None and iou(p, real[k]) >= IOU)
        if ok[-1]:
            libres.remove(k)
    return ok


total = {"arboles": 0, "antes": [0, 0], "despues": [0, 0]}
fotos = []
prueba = [i for i in cfg["images"] if i["split"] == "test"]
# Las láminas son 10 fotos repartidas por toda la lista, no las mejores.
laminas = {prueba[k * len(prueba) // 10]["name"] for k in range(10)} if len(prueba) >= 10 else {i["name"] for i in prueba}
for im in prueba:
    with rasterio.open(salida / im["raster"]) as s:
        rgb, tr, lado = s.read().transpose(1, 2, 0), s.transform, s.width
    real = cajas(salida / im["labels"], tr, lado)
    total["arboles"] += len(real)
    fila = {"foto": im["name"], "arboles": len(real)}
    paneles = []
    for k, titulo in (("antes", "DeepForest original"), ("despues", "Entrenado con FloRast")):
        pred = cajas(salida / k / f"{im['name']}.geojson", tr, lado)
        ok = aciertos(pred, real)
        fila[k] = {"aciertos": sum(ok), "de_mas": len(ok) - sum(ok)}
        total[k][0] += sum(ok)
        total[k][1] += len(ok) - sum(ok)
        paneles.append((f"{titulo}: {sum(ok)} de {len(real)}, {len(ok) - sum(ok)} de más", pred, ok))
    fotos.append(fila)
    if im["name"] not in laminas:
        continue
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.6))
    for a in ax:
        a.imshow(rgb)
        a.axis("off")
    ax[0].set_title(f"Árboles etiquetados a mano: {len(real)}", fontsize=14)
    for c in real:
        ax[0].add_patch(plt.Rectangle(c[:2], c[2] - c[0], c[3] - c[1], fill=False, ec="yellow", lw=1.8))
    for a, (t, pred, ok) in zip(ax[1:], paneles):
        a.set_title(t, fontsize=14)
        for c, bien in zip(pred, ok):
            a.add_patch(plt.Rectangle(c[:2], c[2] - c[0], c[3] - c[1], fill=False, lw=1.8,
                                      ec="#00e5ff" if bien else "#ff3030"))
    fig.suptitle(f"{im['name']} · vuelo que no se usó al entrenar · celeste: acierto, rojo: de más", fontsize=15)
    plt.tight_layout()
    plt.savefig(ver / f"{im['name']}.png", dpi=80)
    plt.close()
(aqui / "resultados" / "comparacion.json").write_text(
    json.dumps({"iou": IOU, "total": total, "fotos": fotos}, indent=1), encoding="utf-8")
print(total)
