# Prueba 05 · Detección de árboles con DeepForest en Rust

**Pregunta:** ¿FloRast puede correr el detector de árboles DeepForest (RetinaNet
ResNet-50 con FPN, pesos `weecology/deepforest-tree`, licencia MIT) en Rust puro, sin
Python, y obtener las mismas cajas que el DeepForest original?

**Respuesta: sí.** FloRast (Rust, sin PyTorch) da **las mismas 688 cajas** que el DeepForest original
(versión 2.1.0) en las 18 fotos: los bordes difieren a lo más 0,00006 píxeles y los puntajes 0,000001.
Corrida en GitHub Actions con FloRast `f8f8b15`.

## Resultados

| | Aciertos (de 592 copas) | Falsos positivos | Precisión | Exhaustividad | Tiempo (18 fotos) |
|---|---|---|---|---|---|
| **FloRast** (Rust) | 420 | 268 | 0,61 | 0,71 | 98 s |
| DeepForest (Python, PyTorch) | 420 | 268 | 0,61 | 0,71 | 25 s |

- **Iguales:** 688 de 688 cajas emparejadas casi exactas.
- **Memoria de FloRast:** pico real de 283 MiB, medido cada 50 ms.
- **Velocidad:** FloRast es unas 4 veces más lento que PyTorch en CPU. Hay que optimizarlo.
- La configuración de DeepForest se leyó del paquete real: umbral 0,1, NMS 0,05, redimensionado a 800 y
  normalización de ImageNet.

![BART](resultados/2_BART_050_2019.png)
![DSNY_025](resultados/4_DSNY_025_2018.png)

Todos los números están en [`resultados/comparacion.json`](resultados/comparacion.json).

## Lo que se corrigió en el camino

En la primera corrida (FloRast `21b1d3e`) las cajas eran casi iguales, pero no idénticas: 618 de 681
emparejadas. La causa estaba en las fotos NEON, que declaran 255 como "sin dato" aunque 255 también es el
blanco. FloRast trataba esos píxeles como vacíos y DeepForest los usaba tal cual. Ahora la detección
ignora el nodata por defecto, como DeepForest (`use_nodata=False`).

## Qué se compara

- **FloRast** (`detect_trees`, Rust) contra **DeepForest** (paquete de Python), con los
  mismos pesos sobre las mismas 18 fotos NEON de 10 cm de la prueba 04.
- Ambos frente a la verdad: los rectángulos que encierran las 592 copas delineadas a
  mano. Un acierto es una caja con IoU ≥ 0,4, el criterio de la evaluación de DeepForest.
- Tiempo y memoria de FloRast (pico de RSS muestreado cada 50 ms).

## Cómo se corre

En GitHub Actions (`.github/workflows/prueba05.yml`), nunca en el PC del usuario:

1. `../04_copas_arboles/preparar_datos.py`: fotos y copas NEON (11 MiB).
2. `preparar.py`: pesos de DeepForest (~130 MB) y configuración.
3. `detect_trees` de FloRast, compilado en modo release.
4. `deepforest_ref.py`: el DeepForest original.
5. `comparar.py`: números y figuras en `resultados/`.

## Advertencia

DeepForest se entrenó con datos NEON. No se sabe si alguna de estas fotos estuvo en su
entrenamiento, así que su exactitud aquí puede ser optimista. Lo central de esta prueba
es que FloRast reproduzca a DeepForest, no la exactitud absoluta.
