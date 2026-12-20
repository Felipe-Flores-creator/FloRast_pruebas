"""Láminas de la prueba 03: elegir 10 o 5 m, y comprobar con el valor real.

    python calcular.py      (antes, una vez)
    python graficar.py      (escribe en resultados/mejora_resolucion_5m/ de la raíz)
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from calcular import AQUI, ORDEN, RES, SALIDA, indice, leer, promedio, suave

DESTINO = os.path.normpath(os.path.join(AQUI, "..", "..", "resultados", "mejora_resolucion_5m"))
CREDITO = "Contiene datos modificados de Copernicus Sentinel-2. Procesado con FloRast"
NBR = dict(cmap="RdYlGn", vmin=-0.45, vmax=0.65)
NDVI = dict(cmap="RdYlGn", vmin=0, vmax=0.9)
ERROR = dict(cmap="magma", vmin=0, vmax=0.25)


def color(a, tope=0.28):
    return np.clip(a / tope, 0, 1) ** 0.7


def lamina(nombre, titulo, filas, pie=""):
    """`filas`: lista de (paneles, escala, rótulo de la barra); panel: (título, matriz o None)."""
    h, w = filas[0][0][0][1].shape[:2]
    n, lado = max(len(f[0]) for f in filas), 5.2
    alto = lado * h / w
    ancho, total = lado * n + 1.1, (alto + 0.45) * len(filas) + 1.0
    fig = plt.figure(figsize=(ancho, total))
    for i, (paneles, escala, rotulo) in enumerate(filas):
        y = total - 0.6 - (i + 1) * (alto + 0.45)
        for k, (t, a) in enumerate(paneles):
            if a is None:
                continue
            ax = fig.add_axes([(0.08 + k * lado) / ancho, y / total, (lado - 0.12) / ancho, alto / total])
            im = ax.imshow(a, interpolation="nearest", aspect="auto", **(escala or {}))
            ax.set_title(t, fontsize=13)
            ax.axis("off")
        if escala:
            eje = fig.add_axes([(lado * n + 0.08) / ancho, (y + 0.1) / total, 0.18 / ancho, (alto - 0.2) / total])
            fig.colorbar(im, cax=eje).set_label(rotulo)
    fig.suptitle(titulo, fontsize=17, fontweight="bold", y=1 - 0.15 / total)
    fig.text(0.5, 0.12 / total, (pie + "  ·  " if pie else "") + CREDITO, ha="center", fontsize=9, color="#666666")
    fig.savefig(os.path.join(DESTINO, nombre), dpi=110, facecolor="white")
    plt.close(fig)
    print("Guardado", nombre)


def corte(a, z, f=1):
    """`z`: (fila, columna, alto, ancho); `f`: píxeles de `a` por cada uno de `z`."""
    r, c, h, w = (int(v * f) for v in z)
    return a[r:r + h, c:c + w]


def corte(a, z, f=1):
    """`z`: (fila, columna, alto, ancho) en píxeles de 10 m; `f`: píxeles de `a` por cada uno de 10 m."""
    r, c, h, w = (int(v * f) for v in z)
    return a[..., r:r + h, c:c + w]


def lugar(nombre, z):
    b = dict(zip(ORDEN, leer(os.path.join(SALIDA, f"bandas_{nombre}.tif"))))
    diez, cinco = (leer(os.path.join(RES, f"indices_{nombre}_{r}m.tif")) for r in (10, 5))
    return b, diez, cinco, z


def incendio():
    b, diez, cinco, z = lugar("vina", (150, 230, 110, 130))
    viejo = indice(promedio(b["B08"], 2), promedio(b["B12"], 2))
    lamina("1_nbr_elegir_resolucion.png", "NBR del incendio de Viña del Mar: usted elige la resolución", [([
        ("Original de Sentinel-2, 20 m", corte(viejo, z, 0.5)),
        ("FloRast, resolution=10", corte(diez[1], z)),
        ("FloRast, resolution=5", corte(cinco[1], z, 2))], NBR, "NBR")])
    lamina("2_nbr_comun_o_florast.png", "NBR a 5 m: ampliación común o FloRast", [([
        ("Original, 20 m", corte(viejo, z, 0.5)),
        ("Ampliación común (cúbica), 5 m", corte(suave(viejo, 4), z, 2)),
        ("FloRast, 5 m", corte(cinco[1], z, 2))], NBR, "NBR")])


def ndvi(nombre, titulo, numero, z):
    b, diez, cinco, z = lugar(nombre, z)
    viejo = indice(b["B08"], b["B04"])
    rgb = np.dstack([b[k] for k in ("B04", "B03", "B02")])
    nuevo = leer(os.path.join(SALIDA, f"color_{nombre}_5m.tif"))
    lamina(f"{numero}_color_{titulo}.png", f"Color, {titulo}: de 10 m a 5 m", [([
        ("Original, 10 m", color(corte(rgb.transpose(2, 0, 1), z).transpose(1, 2, 0))),
        ("Ampliación común (cúbica), 5 m", color(np.dstack([corte(suave(rgb[..., i], 2), z, 2) for i in range(3)]))),
        ("FloRast, 5 m", color(corte(nuevo[[2, 1, 0]], z, 2).transpose(1, 2, 0)))], None, "")])
    lamina(f"{numero + 1}_ndvi_{titulo}.png", f"NDVI, {titulo}: de 10 m a 5 m", [([
        ("Original, 10 m", corte(viejo, z)),
        ("Ampliación común (cúbica), 5 m", corte(suave(viejo, 2), z, 2)),
        ("FloRast, 5 m", corte(cinco[0], z, 2))], NDVI, "NDVI")])


def comprobar(nombre, lugar_, cual, z, titulo, escala):
    d = np.load(os.path.join(SALIDA, f"verif_{lugar_}_{cual}.npz"))
    f = d["real"].shape[0] // d["entrada"].shape[0]
    real, comun, nuevo = (corte(d[k], z) for k in ("real", "comun", "florast"))
    err = [np.abs(a - real) for a in (comun, nuevo)]
    medio = [f"{np.nanmean(e):.3f}".replace(".", ",") for e in err]
    lamina(nombre, titulo, [
        ([("Entrada empeorada", corte(d["entrada"], z, 1 / f)), ("Ampliación común (cúbica)", comun),
          ("FloRast", nuevo), ("REAL", real)], escala, cual.upper()),
        ([("", None), (f"Error de la común (medio {medio[0]})", err[0]),
          (f"Error de FloRast (medio {medio[1]})", err[1]), ("", None)], ERROR, "Error")],
        "Se empeoró la imagen real hasta la escala de entrada, y se reconstruyó al mismo factor que para llegar a 5 m. "
        "Negro es acierto")


def main():
    os.makedirs(DESTINO, exist_ok=True)
    incendio()
    ndvi("ohiggins", "campo", 3, (30, 30, 70, 85))
    ndvi("santiago", "ciudad", 5, (40, 40, 70, 85))
    comprobar("7_comprobacion_nbr.png", "vina", "nbr", (40, 60, 70, 85), "¿Acierta? NBR del incendio frente al real", NBR)
    comprobar("8_comprobacion_ndvi_ciudad.png", "santiago", "ndvi", (40, 40, 70, 85), "¿Acierta? NDVI en ciudad frente al real", NDVI)


if __name__ == "__main__":
    main()
