# Prueba 06: entrenar un detector de árboles propio

**Pregunta:** si ajusto DeepForest con fotos etiquetadas, usando solo FloRast, ¿detecta mejor en vuelos que no vio?

- **Fotos:** [OAM-TCD](https://huggingface.co/datasets/restor/tcd) (Restor / ETH Zürich), fotos de OpenAerialMap de
  todo el mundo a 10 cm, CC BY 4.0. El origen y la licencia de cada una quedan en `resultados/fotos.csv`.
- **División**, fijada antes de ver resultados: hasta 160 recortes de 40 × 40 m para entrenar, 40 para validar y 60
  para probar. Ningún vuelo está en dos grupos.
- **Modelo de partida:** los pesos de DeepForest (`weecology/deepforest-tree`, MIT).
- **Límite:** solo se usan recortes con árboles separados; no mide bosque cerrado.

Corre en GitHub: `preparar.py`, `entrenar.py` y `graficar.py`. Las láminas de antes y después quedan en
[`resultados/detector_entrenado`](../../resultados/detector_entrenado).
