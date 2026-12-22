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

## Resultados

60 fotos de vuelos que no se usaron al entrenar, con 708 árboles etiquetados. Una caja acierta si calza con un árbol con
IoU de 0,5 o más. Umbral de puntaje por defecto (0,1).

| Detector | Árboles encontrados | Cajas de más | Precisión |
|---|---|---|---|
| DeepForest original | 183 (26 %) | 998 | 15 % |
| **Ajustado con FloRast** | **442 (62 %)** | 1.745 | 20 % |

El mAP que mide FloRast sube de 0,10 a 0,44. Encontró más árboles en 55 de las 60 fotos y menos en 1. (FloRast cuenta
785 árboles en vez de 708, por cómo trata los que quedan cortados en el borde; las proporciones son parecidas.)

- **Entrenar ayudó**, sobre todo con copas grandes, palmas y árboles aislados que el original no veía.
- **Marca demasiado:** 8 de cada 10 cajas no calzan con un árbol etiquetado. Algunas son techos, pasto o canchas; otras
  caen sobre arbustos o árboles, pero no calzan lo suficiente o no estaban etiquetados.
- **Falla en plantaciones de palmas con copas que se tocan** (`test_3617`: 1 de 25).
- La validación todavía mejoraba en la última época: más épocas o fotos podrían ayudar. No se probó.
- Tampoco se midió con un `score_thresh` más alto, que quita cajas de más y también pierde árboles.

Tomó 188 minutos en un servidor Windows de GitHub, sin tarjeta gráfica.
