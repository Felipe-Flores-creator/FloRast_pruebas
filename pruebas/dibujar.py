"""Dibujo de resultados sobre la foto real, para verlos a simple vista en `resultados/`."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def segmentacion(rgb, verdad, pred, titulo, iou, ruta):
    """Tres paneles: la foto, las copas dibujadas a mano y lo que segmentó FloRast.

    `verdad` y `pred` son máscaras booleanas del tamaño de la foto."""
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.8))
    for a in ax:
        a.imshow(rgb)
        a.axis("off")
    ax[0].set_title("Foto", fontsize=14)
    ax[1].set_title("Copas dibujadas a mano (amarillo)", fontsize=14)
    ax[2].set_title(f"FloRast (rojo) · IoU {iou:.2f}", fontsize=14)
    for a, m, color in ((ax[1], verdad, (1, 0.9, 0)), (ax[2], pred, (1, 0.1, 0.1))):
        if m.any():
            capa = np.zeros((*m.shape, 4))
            capa[m] = (*color, 0.32)
            a.imshow(capa, interpolation="nearest")
            a.contour(m.astype(float), [0.5], colors=[color], linewidths=1.6)
        else:
            a.text(0.5, 0.04, "no marcó nada", transform=a.transAxes, ha="center", fontsize=13,
                   color="white", bbox={"facecolor": "black", "alpha": 0.6})
    fig.suptitle(titulo, fontsize=16)
    plt.tight_layout()
    plt.savefig(ruta, dpi=100)
    plt.close()
