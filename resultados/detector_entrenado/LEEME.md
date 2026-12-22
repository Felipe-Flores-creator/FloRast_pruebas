# Detector de árboles, antes y después de entrenarlo con FloRast

Cada lámina muestra una foto de un vuelo que no se usó al entrenar: a la izquierda los árboles etiquetados a mano
(amarillo), al centro DeepForest original y a la derecha el detector ajustado con FloRast. Celeste: acierto. Rojo: de más.
Son 10 fotos repartidas por toda la lista de prueba, no las mejores.

En las 60 fotos de prueba encontró **442 de 708 árboles; el original, 183**. También marcó más cajas de más: 1.745 frente
a 998. Detalle y límites: [prueba 06](../../pruebas/06_entrenar_detector/README.md).

Fotos: [OAM-TCD](https://huggingface.co/datasets/restor/tcd), CC BY 4.0; autores en
[`fotos.csv`](../../pruebas/06_entrenar_detector/resultados/fotos.csv).
