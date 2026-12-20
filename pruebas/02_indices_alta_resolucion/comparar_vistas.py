"""Láminas de comparación: original, ampliación común y FloRast con aprendizaje automático.

    python calcular.py            (antes, una vez)
    python comparar_vistas.py     (escribe en resultados/mejora_resolucion_ml/ de la raíz)
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from calcular import AQUI, LUGARES, RES, SALIDA, bandas, correr, indice, originales, promedio, suave

DESTINO = os.path.normpath(os.path.join(AQUI, "..", "..", "resultados", "mejora_resolucion_ml"))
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


def fino(lugar, z, refl, t, titulo, numero):
    """Color y NDVI, de 10 a 2,5 m. `z`: parte central, en píxeles de 10 m desde la región fina."""
    ruta = os.path.join(SALIDA, f"color_{lugar}_2m5.tif")
    if not os.path.exists(ruta):
        dia = LUGARES[lugar][2]
        correr(ruta, resolution=2.5, bbox=LUGARES[lugar][1], datetime=f"{dia}T00:00:00Z/{dia}T23:59:59Z")
    with rasterio.open(ruta) as d:
        nuevo = np.dstack([d.read(i + 1) * d.scales[i] + d.offsets[i] for i in range(3)])
        v = from_bounds(*d.bounds, transform=t)
    with rasterio.open(os.path.join(RES, f"ndvi_{lugar}_2m5.tif")) as d:
        ndvi = d.read(1)
    r0, c0 = round(v.row_off), round(v.col_off)
    g = (r0 + z[0], c0 + z[1], z[2], z[3])
    rgb = [refl[b] for b in ("B04", "B03", "B02")]
    viejo = indice(refl["B08"], refl["B04"])
    # Cada ampliación se hace sobre la imagen completa y después se recorta.
    lamina(f"{numero}_color_{titulo}.png", f"Imagen en color, {titulo}: de 10 m a 2,5 m", [([
        ("Original, 10 m", color(corte(np.dstack(rgb), g))),
        ("Ampliación común (cúbica)", color(corte(np.dstack([suave(a, 4) for a in rgb]), g, 4))),
        ("FloRast con ML, 2,5 m", color(corte(nuevo, z, 4)))], None, "")])
    lamina(f"{numero + 1}_ndvi_{titulo}.png", f"NDVI, {titulo}: de 10 m a 2,5 m", [([
        ("Original, 10 m", corte(viejo, g)),
        ("Ampliación común (cúbica)", corte(suave(np.nan_to_num(viejo), 4), g, 4)),
        ("FloRast con ML, 2,5 m", corte(ndvi, z, 4))], NDVI, "NDVI")])


def incendio():
    refl, _ = bandas("vina")
    org = originales(refl)
    z = (455, 470, 90, 110)                       # en píxeles de 10 m; 20 m = la mitad
    z = tuple(v // 2 * 2 for v in z)
    trio = ("B12", "B8A", "B04")
    viejo = np.dstack([org[b] if b != "B04" else promedio(org[b], 2) for b in trio])
    nuevo = np.dstack([refl[b] for b in trio])
    lamina("1_infrarrojo_incendio.png", "Incendio de Viña del Mar en infrarrojo (B12, B8A, B04): de 20 m a 10 m", [([
        ("Original, 20 m", color(corte(viejo, z, 0.5), 0.4)),
        ("Ampliación común (cúbica)", color(corte(np.dstack([suave(viejo[..., i], 2) for i in range(3)]), z), 0.4)),
        ("FloRast con ML, 10 m", color(corte(nuevo, z), 0.4))], None, "")])
    viejo = indice(promedio(org["B08"], 2), org["B12"])
    with rasterio.open(os.path.join(RES, "nbr_ndmi_vina_10m.tif")) as d:
        nuevo = d.read(1)
    lamina("2_nbr_incendio.png", "NBR del incendio: de 20 m a 10 m", [([
        ("Original, 20 m", corte(viejo, z, 0.5)),
        ("Ampliación común (cúbica)", corte(suave(np.nan_to_num(viejo), 2), z)),
        ("FloRast con ML, 10 m", corte(nuevo, z))], NBR, "NBR")])


def comprobar(nombre, lugar, cual, z, titulo, px, escala):
    """Arriba, los resultados junto al real; abajo, cuánto se equivoca cada uno."""
    d = np.load(os.path.join(SALIDA, f"verif_{lugar}_{cual}.npz"))
    f = d["real"].shape[0] // d["entrada"].shape[0]
    real, comun, ml = (corte(d[k], z) for k in ("real", "ampliado", "florast"))
    errores = [np.abs(a - real) for a in (comun, ml)]
    medios = [f"{np.nanmean(e):.3f}".replace(".", ",") for e in errores]
    lamina(nombre, titulo, [
        ([("Entrada empeorada, 40 m", corte(d["entrada"], z, 1 / f)), ("Ampliación común (cúbica)", comun),
          (f"FloRast con ML, {px} m", ml), (f"REAL, {px} m", real)], escala, cual.upper()),
        ([("", None), (f"Error de la común (medio {medios[0]})", errores[0]),
          (f"Error de FloRast (medio {medios[1]})", errores[1]), ("", None)], ERROR, "Error")],
        "Error: diferencia con el valor real. Negro es acierto; claro, error. Medio: solo del recorte que se ve")


def main():
    os.makedirs(DESTINO, exist_ok=True)
    incendio()
    fino("ohiggins", (50, 55, 70, 85), *bandas("ohiggins"), "campo", 3)
    fino("santiago", (70, 50, 70, 85), *bandas("santiago"), "ciudad", 5)
    comprobar("7_comprobacion_nbr.png", "vina", "nbr", (220, 220, 60, 76),
              "¿Acierta? NBR del incendio frente al valor real", 20, NBR)
    comprobar("8_comprobacion_ndvi_ciudad.png", "santiago", "ndvi", (240, 120, 96, 120),
              "¿Acierta? NDVI en ciudad frente al valor real", 10, NDVI)


if __name__ == "__main__":
    main()
