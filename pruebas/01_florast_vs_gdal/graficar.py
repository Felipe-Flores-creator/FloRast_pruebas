"""Dibuja los gráficos de la prueba 01 a partir de resultados/medicion.json.

    python graficar.py

Cada cifra sale de la medición; aquí no se escribe ninguna a mano.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
RESULTADOS = os.path.join(AQUI, "resultados")
AZUL, GRIS, NARANJA = "#257de0", "#a3a3a3", "#f47230"
TINTA, TINTA2, EJE, GRILLA = "#191919", "#666666", "#c2c2c2", "#e7e7e7"
F64, F128 = "FloRast, límite 64 MiB", "FloRast, límite 128 MiB"
WARP, WARP_MIN, VRT = "gdalwarp, todos los núcleos", "gdalwarp, mínima memoria", "gdalbuildvrt + gdal_translate"
NOMBRES = {F64: "FloRast (límite 64 MiB)", F128: "FloRast (límite 128 MiB)", WARP: "GDAL: gdalwarp, todos los núcleos",
           WARP_MIN: "GDAL: gdalwarp, mínima memoria", VRT: "GDAL: buildvrt + translate",
           "gdal raster zonal-stats": "GDAL: raster zonal-stats"}
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "text.color": TINTA,
                     "axes.edgecolor": EJE, "xtick.color": TINTA2, "ytick.color": TINTA2})


def numero(v, decimales=0):
    return f"{v:,.{decimales}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def limpiar(ax, grilla):
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    if grilla:
        ax.grid(axis=grilla, color=GRILLA, linewidth=1)


def guardar(fig, archivo):
    fig.savefig(os.path.join(RESULTADOS, archivo), dpi=150, facecolor="white")
    plt.close(fig)
    print("Guardado", archivo)


def titulos(fig, titulo, bajada):
    fig.text(0.03, 0.94, titulo, fontsize=16, fontweight="bold", va="top")
    fig.text(0.03, 0.94 - 0.36 / fig.get_figheight(), bajada, fontsize=11, color=TINTA2, va="top")


def barras(archivo, titulo, bajada, filas, campo, unidad, decimales=0, rango=False):
    """Barras horizontales, de menor a mayor. FloRast en azul; GDAL en gris."""
    filas = sorted(filas, key=lambda f: -f[campo])
    alto = 1.55 + 0.5 * len(filas)
    fig = plt.figure(figsize=(9, alto))
    ax = fig.add_axes([0.34, 0.5 / alto, 0.56, 1 - 1.5 / alto])
    tope = max(f["segundos_max"] if rango else f[campo] for f in filas)
    for i, f in enumerate(filas):
        ax.barh(i, f[campo], height=0.5, color=AZUL if f["caso"].startswith("FloRast") else GRIS)
        fin = f[campo]
        if rango:
            ax.plot([f["segundos_min"], f["segundos_max"]], [i, i], color=TINTA, linewidth=1.5)
            fin = max(fin, f["segundos_max"])
        ax.text(fin + tope * 0.015, i, f"{numero(f[campo], decimales)} {unidad}", va="center",
                fontweight="bold" if f["caso"].startswith("FloRast") else "normal")
    ax.set_yticks(range(len(filas)), [NOMBRES[f["caso"]] for f in filas], color=TINTA)
    ax.set_xlim(0, tope * 1.17)
    ax.set_xticks([])
    limpiar(ax, None)
    ax.axvline(0, color=EJE, linewidth=1)
    titulos(fig, titulo, bajada)
    if rango:
        fig.text(0.03, 0.14 / alto, "Barra: mediana. Línea negra: de la corrida más rápida a la más lenta.", fontsize=9.5, color=TINTA2)
    guardar(fig, archivo)


def memoria_segun_vuelos(mosaicos):
    fig = plt.figure(figsize=(9, 4.9))
    ax = fig.add_axes([0.08, 0.14, 0.63, 0.64])
    x = [m["vuelos"] for m in mosaicos]
    for caso, color in ((WARP, NARANJA), (WARP_MIN, GRIS), (F64, AZUL)):
        y = [next(f["memoria_mib"] for f in m["filas"] if f["caso"] == caso) for m in mosaicos]
        ax.plot(x, y, color=color, linewidth=2, marker="o", markersize=8, markeredgecolor="white", markeredgewidth=1.5, clip_on=False)
        ax.annotate(f"{NOMBRES[caso].replace('GDAL: ', '').replace(', ', ',' + chr(10)).replace(' (', chr(10) + '(')}: {numero(y[-1])} MiB",
                    (x[-1], y[-1]), xytext=(12, {F64: -10, WARP_MIN: 14}.get(caso, 0)), textcoords="offset points",
                    va="center", annotation_clip=False, fontweight="bold" if caso == F64 else "normal")
    ax.set_xticks(x)
    ax.set_ylim(0)
    ax.set_xlabel("Vuelos de dron unidos", color=TINTA2)
    ax.yaxis.set_major_formatter(lambda v, _: f"{numero(v)} MiB" if v else "0")
    limpiar(ax, "y")
    titulos(fig, "Con FloRast, la memoria casi no crece al agregar vuelos", f"Memoria máxima del proceso al unir {', '.join(map(str, x[:-1]))} y {x[-1]} vuelos reales. Menos es mejor")
    guardar(fig, "2_memoria_segun_vuelos.png")


def resumen(d):
    ultimo = d["mosaicos"][-1]
    mem = {f["caso"]: f["memoria_mib"] for f in ultimo["filas"]}
    px = next(f["pixeles_distintos"] for f in ultimo["filas"] if f["caso"] == F64)
    total = ultimo["ancho"] * ultimo["alto"]
    datos = [
        (f"{numero(mem[WARP] / mem[F64], 1)} veces", "menos memoria", f"{mem[F64]} MiB, frente a {mem[WARP]} de gdalwarp con\ntodos los núcleos y {mem[WARP_MIN]} ajustado a mano"),
        (f"{numero(px)} diferencias", "con el resultado de GDAL", f"en {numero(total / 1e6)} millones de píxeles\ncomparados uno a uno con gdalwarp"),
        (f"{numero(d['control']['cancelar_ms'])} ms", "para cancelar", f"y quedaron {len(d['control']['archivos_tras_cancelar'])} archivos\na medias en el disco"),
        ("1 comando", "para instalar", "pip install florast\nNo necesita GDAL"),
    ]
    fig = plt.figure(figsize=(12, 3.5))
    titulos(fig, "Qué gana con FloRast", f"Medido al unir {ultimo['vuelos']} vuelos de dron reales de Viña del Mar y Quilpué")
    for i, (cifra, que, detalle) in enumerate(datos):
        x = 0.03 + i * 0.245
        fig.text(x, 0.60, cifra, fontsize=25, fontweight="semibold", va="center")
        fig.text(x, 0.43, que, fontsize=13, fontweight="bold", va="center")
        fig.text(x, 0.33, detalle, fontsize=10.5, color=TINTA2, va="top", linespacing=1.4)
        if i:
            fig.add_artist(plt.Line2D([x - 0.018] * 2, [0.12, 0.70], color=GRILLA, linewidth=1))
    guardar(fig, "0_resumen.png")


def main():
    with open(os.path.join(RESULTADOS, "medicion.json"), encoding="utf-8") as f:
        d = json.load(f)
    ultimo = d["mosaicos"][-1]
    n, mpx = ultimo["vuelos"], numero(ultimo["ancho"] * ultimo["alto"] / 1e6)
    resumen(d)
    barras("1_memoria.png", "FloRast une los vuelos con menos memoria",
           f"Memoria máxima al unir {n} vuelos reales ({mpx} millones de píxeles). Menos es mejor", ultimo["filas"], "memoria_mib", "MiB")
    memoria_segun_vuelos(d["mosaicos"])
    barras("3_tiempo.png", "Cuánto tarda cada uno", f"Segundos para unir {n} vuelos reales. Menos es mejor",
           ultimo["filas"], "segundos", "s", rango=True)
    barras("4_zonas_memoria.png", "Estadísticas por hectárea: memoria",
           "Memoria máxima sobre el mosaico de 4 vuelos. Menos es mejor", d["zonal"], "memoria_mib", "MiB")


if __name__ == "__main__":
    main()
