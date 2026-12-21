# 04 · Copas de árboles con una red entrenada en Rust

**Pregunta:** ¿puede FloRast entrenar, solo en Rust y con memoria acotada, una red que encuentre copas de árboles en
fotos aéreas de bosques que **nunca vio**? ¿Le gana a un método simple sin entrenamiento?

> **Estado:** preparada; **los resultados aún no existen**. El entrenamiento corre en GitHub Actions (Windows),
> no en un PC de 8 GB. Cuando corra, esta página tendrá los números y las figuras.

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
