"""Crea las imágenes de vistas/ con los datos reales y lo que escribió probar.py.

    python probar.py
    python crear_vistas.py        (pide `pip install -r requirements.txt`)
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import LightSource

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "libreria"))
import florast  # noqa: E402

VISTAS, RES = os.path.join(AQUI, "vistas"), os.path.join(AQUI, "resultados")
TILES = [os.path.join(AQUI, "datos", "tiles_dron", f"vuelo_{n}.tif") for n in ("116", "117", "118", "rosita_serrano")]
CREDITO = "Imágenes: Ariel López / OpenAerialMap, CC-BY 4.0"


def reducido(ruta, salida):
    """FloRast lo reduce a 25 cm; el borde negro queda transparente."""
    florast.mosaic([ruta], salida, nodata=0, resolution=0.25).result()
    return rgba(salida)


def rgba(ruta):
    with rasterio.open(ruta) as r:
        a = np.moveaxis(r.read([1, 2, 3]), 0, -1)
    return np.dstack([a, np.where(a.any(axis=2), 255, 0).astype("uint8")])


def guardar(fig, nombre, pie):
    fig.text(0.5, 0.015, pie, ha="center", fontsize=9, color="#666666")
    fig.savefig(os.path.join(VISTAS, nombre), dpi=110, facecolor="white")
    plt.close(fig)
    print("Guardado", nombre)


def main():
    os.makedirs(VISTAS, exist_ok=True)
    temporal = os.path.join(RES, "_vista.tif")
    fig, ejes = plt.subplots(1, 4, figsize=(13, 6.2))
    for ax, t in zip(ejes, TILES):
        ax.imshow(reducido(t, temporal), interpolation="antialiased")
        ax.set_title(os.path.basename(t), fontsize=11)
        ax.axis("off")
    os.remove(temporal)
    fig.suptitle("Entrada: 4 vuelos de dron reales, tal como se publicaron (cada uno a su escala)", fontsize=15, fontweight="bold")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.05, wspace=0.04)
    guardar(fig, "1_vuelos_de_entrada.png", CREDITO)

    fig, ax = plt.subplots(figsize=(6.4, 12))
    ax.imshow(rgba(os.path.join(RES, "ortomosaico_25cm.tif")), interpolation="antialiased")
    ax.axis("off")
    ax.set_title("Salida: los 4 vuelos unidos por FloRast", fontsize=15, fontweight="bold")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.95, bottom=0.04)
    guardar(fig, "2_ortomosaico.png", CREDITO)

    fig, ejes = plt.subplots(1, 2, figsize=(13, 7))
    luz = LightSource(315, 45)
    for ax, archivo, celda, titulo in ((ejes[0], "superficie_dsm.tif", 0.5, "Superficie: techos y copas"),
                                       (ejes[1], "terreno_dtm.tif", 1.0, "Terreno: solo puntos de suelo")):
        with rasterio.open(os.path.join(RES, archivo)) as r:
            z = np.ma.masked_invalid(r.read(1, masked=True).astype("float64"))
        lleno = z.filled(float(z.mean()))
        sombra = luz.hillshade(lleno, dx=celda, dy=celda)
        im = ax.imshow(z, cmap="viridis", vmin=565, vmax=595, interpolation="nearest")
        ax.imshow(np.ma.masked_array(sombra, np.ma.getmaskarray(z)), cmap="gray", alpha=0.45, interpolation="nearest")
        ax.set_title(titulo, fontsize=13)
        ax.axis("off")
    fig.suptitle("LiDAR real de Interlaken, Suiza: 2,2 millones de puntos", fontsize=15, fontweight="bold")
    fig.subplots_adjust(left=0.01, right=0.9, top=0.89, bottom=0.05, wspace=0.03)
    fig.colorbar(im, cax=fig.add_axes([0.915, 0.15, 0.015, 0.64]), extend="max").set_label("Altura (m s. n. m.)")
    guardar(fig, "3_lidar_superficie_y_terreno.png", "Datos: ©swisstopo, swissSURFACE3D. Blanco: sin dato (bajo los techos no hay puntos de suelo)")


if __name__ == "__main__":
    main()
