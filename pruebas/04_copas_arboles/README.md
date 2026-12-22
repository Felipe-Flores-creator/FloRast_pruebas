# 04 · Copas de árboles con una red entrenada en Rust

**Pregunta:** ¿puede FloRast entrenar, solo en Rust y con memoria acotada, una red que encuentre copas de árboles en
fotos aéreas de bosques que **nunca vio**? ¿Le gana a un método simple sin entrenamiento?

**Respuesta corta:** sí entrena y funciona en bosques que no vio, pero **gana por poco** al índice de verdor: IoU de
copa **0,45 frente a 0,42**. Es mucho más precisa (lo que marca como copa casi siempre lo es: 84 % frente a 60 %),
pero encuentra solo la mitad de las copas. En coníferas con sombra (TEAK) fallan los dos métodos.

Entrenada en GitHub Actions (Windows, 4 núcleos, sin GPU) con FloRast `3a4fbd9`: 40 épocas en 61 min.

## Resultados en los 3 bosques de prueba (5 fotos, nunca vistas)

| | IoU copa | F1 copa | Precisión | Exhaustividad | Exactitud global |
|---|---|---|---|---|---|
| **FloRast U-Net** | **0,45** | **0,62** | **0,84** | 0,50 | **83 %** |
| Verdor ExG + Otsu (sin entrenar) | 0,42 | 0,59 | 0,60 | **0,59** | 77 % |

Por foto (IoU de copa):

| Foto | Bosque | U-Net | ExG | Qué pasó |
|---|---|---|---|---|
| BART_050 | New Hampshire, latifoliadas | **0,72** | 0,70 | Las dos aciertan; la U-Net da copas limpias y ExG un moteado |
| DSNY_002 | Florida, un árbol | **0,30** | 0,04 | ExG marca todo el pasto verde; la U-Net no |
| DSNY_025 | Florida | 0,31 | **0,56** | La U-Net se pierde las copas oscuras (baja exhaustividad) |
| TEAK_049 | Sierra Nevada, coníferas | 0,02 | 0,02 | Las dos fallan: copas oscuras con mucha sombra, distintas a lo entrenado |
| TEAK_718 | Sierra Nevada, un árbol | 0,00 | 0,01 | Un solo árbol chico entre rocas |

Las figuras corresponden a la versión 2 (ver más abajo); la tabla de arriba, a la versión 1.

![Entrenamiento](resultados/0_entrenamiento.png)
![BART](resultados/2_BART_050_2019.png)
![DSNY_025](resultados/4_DSNY_025_2018.png)
![TEAK_049](resultados/5_TEAK_049_2018.png)

Más figuras y todos los números en [`resultados/`](resultados/) (`metricas.json`, `epocas.jsonl`). Los números de la
versión 1 están en el commit `330da5d`.

## Lo que hay que decir con honestidad

- **Pocos datos:** 12 fotos de entrenamiento (40 × 40 m cada una). Con tan poco, ganarle claramente a un índice
  simple no está asegurado; es el resultado esperable de una red pequeña (0,49 millones de parámetros) entrenada
  desde cero, sin pesos preentrenados.
- **La validación salta mucho** (IoU entre 0,05 y 0,62 según la época) porque es una sola foto con 8 copas. El
  modelo usado es el de la última época, no el mejor en validación.
- **Memoria:** el entrenamiento reservó 469 MiB en el presupuesto de FloRast (límite elegido: 2048 MiB). El RSS
  medido al final de cada época fue 49 MiB, pero ese muestreo **no capta el pico** dentro de la época: el pico
  real queda por medir.
- No se comparó con DeepForest (que es detección de cajas, no segmentación): eso es la siguiente prueba.

## Versión 2: encoder ResNet-18 preentrenado

Se probó lo que parecía faltar en la versión 1: un encoder ResNet-18 preentrenado en ImageNet (torchvision,
BSD-3-Clause), tasa de aprendizaje con decaimiento coseno, la mejor época según validación y el pico real de
memoria. FloRast `21b1d3e`, 25 épocas en 83 min, 14,4 millones de parámetros.

**No mejoró.** En conjunto queda igual o apenas por debajo de la versión 1:

| | IoU copa | F1 copa | Precisión | Exhaustividad | Exactitud global |
|---|---|---|---|---|---|
| U-Net simple (versión 1) | **0,45** | **0,62** | **0,84** | 0,50 | **83 %** |
| U-Net con ResNet-18 (versión 2) | 0,43 | 0,60 | 0,81 | 0,48 | 82 % |
| Verdor ExG + Otsu (sin entrenar) | 0,42 | 0,59 | 0,60 | **0,59** | 77 % |

| Foto (IoU de copa) | Versión 1 | Versión 2 | ExG |
|---|---|---|---|
| BART_050 | 0,72 | **0,77** | 0,70 |
| DSNY_002 | **0,30** | 0,02 | 0,04 |
| DSNY_025 | 0,31 | 0,00 | **0,56** |
| TEAK_049 | 0,02 | **0,12** | 0,02 |
| TEAK_718 | 0,00 | 0,00 | 0,01 |

- **Es muy despareja:** es la mejor en el bosque cerrado de BART, pero en Florida (DSNY) casi no marca copas.
- **Se sobreajusta:** la mejor época fue **la primera**. Desde ahí la pérdida de entrenamiento sigue bajando (de 0,54
  a 0,23), mientras el IoU de copa en validación cae de 0,64 a 0,27. Son muchos parámetros para 12 fotos.
- **La validación es una sola foto**, así que elegir la época con ella es casi un sorteo.
- **Memoria:** pico real de RSS de **576 MiB**; FloRast había reservado 1519 MiB. La reserva es segura, pero
  bastante más alta de lo necesario.

## Cómo mejorarlo (siguiente paso)

Lo que limita es la **cantidad de datos**, no la red: hacen falta más fotos etiquetadas de más bosques, y varias de
ellas en validación.

## Datos

[Subconjunto de NeonTreeEvaluation con delineaciones manuales](https://zenodo.org/records/15420565)
(CC-BY-4.0): 18 ortofotos RGB de 10 cm (40 × 40 m) de 12 bosques de EE. UU., con 592 copas dibujadas a mano.
Las imágenes y las cajas vienen de [NeonTreeEvaluation](https://zenodo.org/records/4770593) (weecology).

## Cómo se prueba (fijado antes de ver resultados)

- **Bosques separados:** se prueba en TEAK (Sierra Nevada, coníferas), DSNY (Florida) y BART (New Hampshire,
  latifoliadas); se valida en OSBS; se entrena con los otros 8 bosques. Ningún bosque está en dos grupos.
- **Modelo:** U-Net de FloRast (burn, Rust puro, CPU), chips de 128 px, aumentos por giros y espejos.
- **Línea base sin entrenamiento:** índice de verdor ExG = 2g − r − b con umbral de Otsu calculado en las
  imágenes de entrenamiento.
- **Métricas:** IoU, F1, precisión y exhaustividad de la clase "copa", por imagen y en total.

## Lo que hay que saber

- Tres archivos de copas (BART, BONA_005, SERC) se guardaron en la zona UTM 11, lejos de su zona real, y uno
  (ABBY_076) en grados. `preparar_datos.py` los lleva al sistema de su imagen con pyproj; con eso calzan
  dentro de los 40 m de cada foto.
- Algunas fotos tienen un solo árbol (DSNY_002, TEAK_718, SJER_234) y en otras hay arbustos sin marcar:
  es ruido propio del dataset.

## Repetir

```powershell
python preparar_datos.py          # baja 11 MiB y arma salida/config.json
cargo run --release -p florast-ml --features nn --example train_segmenter -- salida/config.json   # desde FloRast
python graficar.py
```
