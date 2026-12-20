"""Crea las imágenes de resultados/ con lo que escribió calcular.py."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from calcular import RES, SALIDA, bandas, indice, originales

CREDITO = "Contiene datos modificados de Copernicus Sentinel-2. Procesado con FloRast"
NBR = dict(cmap="RdYlGn", vmin=-0.45, vmax=0.65)
NDVI = dict(cmap="RdYlGn", vmin=0, vmax=0.9)


def color(refl):
    rgb = np.dstack([refl[b] for b in ("B04", "B03", "B02")])
    return np.clip(rgb / 0.28, 0, 1) ** 0.7


def lamina(nombre, titulo, paneles, barra, escala, pie=""):
    """`paneles`: (título, matriz, es índice). Píxeles sin suavizar, para ver su tamaño real."""
    h, w = paneles[0][1].shape[:2]
    n = len(paneles)
    ancho = 5.2 * n + 1.1                 # 1,1 pulgadas para la barra de color
    alto = 5.15 * h / w
    fig, ejes = plt.subplots(1, n, figsize=(ancho, alto + 1.7))
    for ax, (t, a, es) in zip(ejes, paneles):
        im = ax.imshow(a, interpolation="nearest", **(escala if es else {}))
        if es:
            mapa = im
        ax.set_title(t, fontsize=13)
        ax.axis("off")
    total = alto + 1.7
    fig.suptitle(titulo, fontsize=16, fontweight="bold", y=1 - 0.18 / total)
    fig.subplots_adjust(left=0.1 / ancho, right=(ancho - 1.1) / ancho, top=1 - 0.95 / total, bottom=0.5 / total, wspace=0.03)
    eje = fig.add_axes([(ancho - 1.0) / ancho, 0.6 / total, 0.18 / ancho, (alto - 0.2) / total])
    fig.colorbar(mapa, cax=eje).set_label(barra)
    fig.text(0.5, 0.13 / total, (pie + "  ·  " if pie else "") + CREDITO, ha="center", fontsize=9,
             color="#666666")
    fig.savefig(os.path.join(RES, nombre), dpi=110, facecolor="white")
    plt.close(fig)
    print("Guardado", nombre)


def corte(a, fila, col, alto, ancho, f=1):
    """Recorte dado en píxeles de 10 m; `f`: píxeles de `a` por cada uno de 10 m."""
    return a[tuple(slice(int(i * f), int((i + n) * f)) for i, n in ((fila, alto), (col, ancho)))]


def incendio():
    refl, _ = bandas("vina")
    org = originales(refl)
    viejo = indice(org["B08"][: org["B12"].shape[0] * 2, : org["B12"].shape[1] * 2]
                   .reshape(org["B12"].shape[0], 2, -1, 2).mean((1, 3)), org["B12"])
    with rasterio.open(os.path.join(RES, "nbr_ndmi_vina_10m.tif")) as d:
        nbr = d.read(1)
    rgb = color(refl)
    lamina("1_nbr_incendio_vina.png", "Incendio de Viña del Mar y Quilpué (febrero de 2024): área quemada en rojo oscuro",
           [("Color real, 8 de marzo de 2024", rgb, False), ("NBR de FloRast, 10 m", nbr, True)], "NBR", NBR)
    for nombre, z, lugar in (("2_nbr_detalle_borde.png", (440, 440, 120, 150), "borde del incendio"),
                             ("3_nbr_detalle_quebradas.png", (860, 980, 120, 150), "quebradas quemadas")):
        lamina(nombre, f"NBR, detalle de 1,5 km: {lugar}",
               [("Color real, 10 m", corte(rgb, *z), False),
                ("Antes: NBR original, 20 m", corte(viejo, *z, 0.5), True),
                ("Después: NBR de FloRast, 10 m", corte(nbr, *z), True)], "NBR", NBR)


def ndvi(nombre, lugar, titulo, filas, cols):
    """`filas` y `cols`: parte central que se muestra, en píxeles de 10 m."""
    refl, t = bandas(lugar)
    with rasterio.open(os.path.join(RES, f"ndvi_{lugar}_2m5.tif")) as d:
        fino, b = d.read(1), d.bounds
    v = from_bounds(*b, transform=t)
    r0, c0 = round(v.row_off), round(v.col_off)
    z = (r0 + filas[0], c0 + cols[0], filas[1], cols[1])
    lamina(nombre, titulo,
           [("Color real, 10 m", corte(color(refl), *z), False),
            ("Antes: NDVI original, 10 m", corte(indice(refl["B08"], refl["B04"]), *z), True),
            ("Después: NDVI de FloRast, 2,5 m", corte(fino, filas[0], cols[0], filas[1], cols[1], 4), True)],
           "NDVI", NDVI)


def verificacion(nombre, lugar, cual, titulo, z, textos, escala):
    """`z`: (fila, columna, alto, ancho) en píxeles de la verdad."""
    d = np.load(os.path.join(SALIDA, f"verif_{lugar}_{cual}.npz"))
    f = d["real"].shape[0] // d["entrada"].shape[0]
    ver = [corte(d["entrada"], *z, 1 / f)] + [corte(d[k], *z) for k in ("ampliado", "florast", "real")]
    lamina(nombre, titulo, [(t, a, True) for t, a in zip(textos, ver)], cual.upper(), escala,
           "FloRast recibió el SWIR a 40 m y, como guía, las bandas de 10 m empeoradas a 20 m" if cual == "nbr"
           else "FloRast recibió solo las bandas empeoradas a 40 m")


def main():
    incendio()
    verificacion("4_nbr_comprobacion.png", "vina", "nbr", "¿Acierta? NBR reconstruido frente al real",
                 (220, 220, 60, 75),
                 ["Entrada: empeorada a 40 m", "Ampliada sin FloRast (cúbica)", "FloRast, 20 m", "Real, 20 m"], NBR)
    ndvi("5_ndvi_campo.png", "ohiggins", "NDVI en campo, O'Higgins (16 de febrero de 2026)", (40, 110), (40, 130))
    ndvi("6_ndvi_ciudad.png", "santiago", "NDVI en ciudad, Santiago (6 de febrero de 2026)", (40, 110), (40, 130))
    verificacion("7_ndvi_comprobacion_ciudad.png", "santiago", "ndvi",
                 "¿Acierta? NDVI en ciudad: aquí FloRast no mejora el valor", (240, 120, 96, 120),
                 ["Entrada: empeorada a 40 m", "Ampliada sin FloRast (cúbica)", "FloRast, 10 m", "Real, 10 m"], NDVI)


if __name__ == "__main__":
    main()
