# Segmentación guiada por el detector: antes y ahora

Las mismas 5 fotos de la prueba 04. Rojo: la red de segmentación entrenada con 12 fotos. Celeste: una elipse dentro
de cada árbol que encontró el detector (DeepForest en FloRast), sin entrenar nada.

| Método (5 fotos juntas) | IoU de copa | Precisión | Exhaustividad |
|---|---|---|---|
| Red entrenada (antes) | 0,43 | 0,81 | 0,48 |
| Verdor ExG | 0,42 | 0,60 | 0,59 |
| Recuadros completos | **0,62** | 0,78 | 0,74 |
| **Elipses (láminas)** | 0,57 | **0,84** | 0,64 |
| Recuadros afinados por color | 0,53 | 0,91 | 0,56 |

**Es un experimento, no una prueba cerrada:**

- En el bosque cerrado (lámina 2, BART) la red sigue siendo mejor: 0,77 frente a 0,53.
- Una elipse no sigue el borde real de la copa.
- DeepForest se entrenó con datos NEON, de donde vienen estas fotos: con otras puede rendir menos.
- Los recuadros se recuperaron de las figuras de la prueba 05 (en BART, 65 de 67), porque no se guardaron.
