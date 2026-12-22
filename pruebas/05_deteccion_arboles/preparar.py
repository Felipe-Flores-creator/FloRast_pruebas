"""Prueba 05: configura la detección de árboles con los datos de la prueba 04.

Requiere haber corrido `../04_copas_arboles/preparar_datos.py` (descarga NEON).
Baja los pesos de DeepForest (`weecology/deepforest-tree`, MIT, ~130 MB) a
`salida/deepforest.safetensors` y escribe `salida/config.json` para el
ejemplo `detect_trees` de FloRast. Corre en CI, no en el PC del usuario.
"""

import json
import urllib.request
from pathlib import Path

aqui = Path(__file__).resolve().parent
datos04 = aqui.parent / "04_copas_arboles" / "salida"
cfg04 = json.loads((datos04 / "config.json").read_text())
salida = aqui / "salida"
salida.mkdir(exist_ok=True)

URL = "https://huggingface.co/weecology/deepforest-tree/resolve/main/model.safetensors"
pesos = salida / "deepforest.safetensors"
if not pesos.exists():
    urllib.request.urlretrieve(URL, pesos)
print("pesos DeepForest:", pesos.stat().st_size, "bytes")

imagenes = [{"name": im["name"], "raster": str(datos04 / im["raster"]),
             "labels": str(datos04 / im["labels"]), "split": im["split"]}
            for im in cfg04["images"]]
config = {"images": imagenes, "model": "deepforest.safetensors", "out": "resultado",
          "iou": 0.4, "memory_mib": 3072}
(salida / "config.json").write_text(json.dumps(config, indent=2))
print(len(imagenes), "imágenes; config en", salida / "config.json")
