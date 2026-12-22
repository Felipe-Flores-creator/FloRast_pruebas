"""Entrena el detector con FloRast, solo con su API de Python, y lo prueba en vuelos que no vio."""

import json
import time
from pathlib import Path

import florast

EPOCAS = 5

aqui = Path(__file__).resolve().parent
salida, resultados = aqui / "salida", aqui / "resultados"
cfg = json.loads((salida / "config.json").read_text())
motor = florast.Engine(memory_mib=6144)
imagenes = [(str(salida / i["raster"]), str(salida / i["labels"]), i["split"]) for i in cfg["images"]]
base, propio = str(salida / "deepforest.safetensors"), str(salida / "detector_propio.safetensors")

t0 = time.time()
job = florast.train_detector(imagenes, propio, base, class_property="tipo", chip=400, stride=400,
                             epochs=EPOCAS, seed=2026, engine=motor)
while not job.wait(120):
    p = job.progress()
    print(f"{(time.time() - t0) / 60:5.0f} min  {p['stage']}  {p['fraction']:.0%}  {p['epochs'][-1:]}", flush=True)
r = job.result()
r["minutos"] = round((time.time() - t0) / 60, 1)
print(json.dumps(r, indent=2, default=str))
(resultados / "metricas.json").write_text(json.dumps(r, indent=2, default=str), encoding="utf-8")

for carpeta, modelo in (("antes", base), ("despues", propio)):
    (salida / carpeta).mkdir(exist_ok=True)
    for i in cfg["images"]:
        if i["split"] == "test":
            florast.detect_objects(str(salida / i["raster"]), modelo, str(salida / carpeta / f"{i['name']}.geojson"),
                                   engine=motor).result()
