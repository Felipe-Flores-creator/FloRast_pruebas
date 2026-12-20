"""Descarga los 3 vuelos de dron que no vienen en el repositorio (98 MB).

    python descargar_datos.py

Son imágenes reales de OpenAerialMap (ver datos/FUENTES.md). Con los 4 de
datos/tiles_dron/ completan los 7 vuelos que usa la prueba 01.
"""
import hashlib
import os
import urllib.request

DESTINO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "tiles_dron_extra")
BASE = "https://oin-hotosm-temp.s3.us-east-1.amazonaws.com/"
VUELOS = {  # archivo: (ruta en OpenAerialMap, SHA-256)
    "vuelo_110.tif": ("65c7efc88931500001717e0f/0/65c7efc88931500001717e10.tif",
                      "1eb1f9aa0f0361abe8ab928725544f9894d108b2f4adb504dfbbbd8f94f20eb2"),
    "vuelo_111.tif": ("65c7c8488931500001717e0a/0/65c7c8488931500001717e0b.tif",
                      "185c6d3523349d9a0c571f4611756cbd78ef61ee6304c98edffe26247a1d96c1"),
    "vuelo_119.tif": ("65c7a7db8931500001717e02/0/65c7a7db8931500001717e03.tif",
                      "0d6d29df4f88aed0607c62cbd53ca3895989d56120494a513c7ad205440f9ffe"),
}


def huella(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        while b := f.read(2**20):
            h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(DESTINO, exist_ok=True)
    for nombre, (ruta, sha) in VUELOS.items():
        destino = os.path.join(DESTINO, nombre)
        if os.path.isfile(destino) and huella(destino) == sha:
            print(f"{nombre}: ya está")
            continue
        print(f"{nombre}: descargando...", flush=True)
        urllib.request.urlretrieve(BASE + ruta, destino + ".parte")
        if huella(destino + ".parte") != sha:
            raise SystemExit(f"{nombre}: el archivo no coincide con el original; intente otra vez")
        os.replace(destino + ".parte", destino)
    print("Listo: los 3 vuelos están completos")


if __name__ == "__main__":
    main()
