"""Mide el mapa de Penco contra el de Copernicus y contra el índice dNBR, y dibuja las láminas."""

import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402

aqui = Path(__file__).resolve().parent
salida = aqui / "salida"
datos, resultados = salida / "datos", aqui / "resultados"
resultados.mkdir(exist_ok=True)
ver = aqui.parents[1] / "resultados" / "area_quemada_penco"
ver.mkdir(parents=True, exist_ok=True)
HA = 20 * 20 / 1e4


def leer(ruta):
    with rasterio.open(ruta) as s:
        return s.read(), s.transform


def dnbr(capas):
    """Caída del índice NBR entre antes y después (más alta = más quemado)."""
    x = (capas.astype("float32") - 1000) / 10000
    nbr = [(x[i + 1] - x[i + 2]) / np.maximum(x[i + 1] + x[i + 2], 0.01) for i in (0, 3)]
    return nbr[0] - nbr[1]


def medir(pred, real, ok):
    p, v = pred[ok], real[ok]
    tp = int((p & v).sum())
    return {"iou": tp / max(int((p | v).sum()), 1), "precision": tp / max(int(p.sum()), 1),
            "exhaustividad": tp / max(int(v.sum()), 1), "hectareas": round(float(p.sum() * HA))}


# El umbral del dNBR se elige en el incendio de entrenamiento, igual que la red: Penco solo mide.
cfg = json.loads((salida / "config.json").read_text())
v3, tr3 = leer(datos / "verdad_03.tif")
d, v = [], []
for i in cfg["images"]:
    if i["split"] == "train":
        c, tr = leer(salida / i["raster"])
        fila = round((tr3.f - tr.f) / 20)
        ok = c[0] > 0
        d.append(dnbr(c)[ok])
        v.append(v3[0, fila:fila + c.shape[1]][ok] == 1)
d, v = np.concatenate(d), np.concatenate(v)
umbral = max(np.arange(0.05, 0.8, 0.01), key=lambda t: ((d > t) & v).sum() / ((d > t) | v).sum())

capas, tr = leer(datos / "penco.tif")
ok = capas[0] > 0
real = leer(datos / "verdad_04.tif")[0][0] == 1
red = leer(salida / "penco_quemado.tif")[0][0] == 1
indice = dnbr(capas) > umbral
m = {"umbral_dnbr": round(float(umbral), 2), "copernicus_ha": round(float((real & ok).sum() * HA)),
     "florast": medir(red, real, ok), "dnbr": medir(indice, real, ok)}
(resultados / "comparacion.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
print(json.dumps(m, indent=2))
shutil.copy(salida / "penco_quemado.tif", ver / "penco_area_quemada_florast.tif")

color = leer(datos / "color_04.tif")[0].transpose(1, 2, 0).astype("float32")
color = np.clip((color - 1000) / 2200, 0, 1) ** 0.8


def capa(a, mascara, rgb, alfa=0.5):
    c = np.zeros((*mascara.shape, 4))
    c[mascara] = (*rgb, alfa)
    a.imshow(c, interpolation="nearest")


def lamina(corte, titulo, ruta, tam):
    fig, ax = plt.subplots(1, 4, figsize=tam)
    for a in ax:
        a.imshow(color[corte])
        a.axis("off")
    r, p, q = real[corte] & ok[corte], red[corte] & ok[corte], indice[corte] & ok[corte]
    ax[0].set_title("Sentinel-2, 22-01-2026", fontsize=13)
    ax[1].set_title("Quemado según Copernicus", fontsize=13)
    capa(ax[1], r, (1, 0.9, 0))
    ax[2].set_title("Quemado según FloRast", fontsize=13)
    capa(ax[2], p, (1, 0.1, 0.1))
    ax[3].set_title("Verde: coinciden · rojo: solo FloRast\nazul: solo Copernicus", fontsize=11)
    capa(ax[3], p & r, (0, 0.85, 0.3), 0.6)
    capa(ax[3], p & ~r, (1, 0.1, 0.1), 0.7)
    capa(ax[3], r & ~p, (0.1, 0.4, 1), 0.7)
    fig.suptitle(titulo, fontsize=15)
    plt.tight_layout()
    plt.savefig(ruta, dpi=95)
    plt.close()
    return medir(p, r, np.ones_like(r)), medir(q, r, np.ones_like(r))


f, i = m["florast"], m["dnbr"]
lamina(np.s_[:, :], f"Incendio de Penco y Concepción · IoU {f['iou']:.2f} · FloRast {f['hectareas']:,} ha, "
       f"Copernicus {m['copernicus_ha']:,} ha".replace(",", "."), ver / "1_todo_el_incendio.png", (19, 8))
# Penco y Lirquén de cerca (esquina en UTM 18 S).
col, fila = ~tr * (676500, 5939500)
c, r = max(int(col), 0), max(int(fila), 0)
lamina(np.s_[r:r + 400, c:c + 400], "Penco y Lirquén de cerca (8 × 8 km)", ver / "2_penco_lirquen.png", (20, 6))
