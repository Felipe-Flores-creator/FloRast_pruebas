"""Entrena una U-Net con el incendio del este y segmenta Penco, solo con la API de Python de FloRast."""

import json
import time
from pathlib import Path

import florast

aqui = Path(__file__).resolve().parent
salida, resultados = aqui / "salida", aqui / "resultados"
resultados.mkdir(exist_ok=True)
cfg = json.loads((salida / "config.json").read_text())
motor = florast.Engine(memory_mib=4096)
imagenes = [(str(salida / i["raster"]), str(salida / i["labels"]), i["split"]) for i in cfg["images"]]
modelo = str(salida / "area_quemada.safetensors")

t0 = time.time()
job = florast.train_segmenter(imagenes, modelo, class_property="tipo", chip=128, stride=96, keep_unlabeled=0.5,
                              base=16, depth=3, epochs=20, batch=8, lr=1e-3, seed=2026, engine=motor)
while not job.wait(60):
    p = job.progress()
    print(f"{(time.time() - t0) / 60:5.0f} min  {p['stage']}  {p['fraction']:.0%}  {p['epochs'][-1:]}", flush=True)
r = job.result()
r["minutos"] = round((time.time() - t0) / 60, 1)
print(json.dumps(r, indent=2, default=str))
(resultados / "metricas.json").write_text(json.dumps(r, indent=2, default=str), encoding="utf-8")
t0 = time.time()
florast.segment(str(salida / "datos" / "penco.tif"), modelo, str(salida / "penco_quemado.tif"), engine=motor).result()
print(f"Penco segmentado en {time.time() - t0:.0f} s")
