# Prueba 05 · Detección de árboles con DeepForest en Rust

**Pregunta:** ¿FloRast puede correr el detector de árboles DeepForest (RetinaNet
ResNet-50 con FPN, pesos `weecology/deepforest-tree`, licencia MIT) en Rust puro, sin
Python, y obtener las mismas cajas que el DeepForest original?

> **Estado:** preparada; **los resultados aún no existen** (se generan en GitHub Actions).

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
