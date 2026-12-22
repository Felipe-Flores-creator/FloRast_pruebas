# Prueba 07: área quemada en el incendio de Penco (enero de 2026)

**Pregunta:** una red entrenada con FloRast en otro incendio, ¿mapea bien el de Penco y Concepción, que nunca vio?

- **Imágenes:** Sentinel-2 L2A del 28-12-2025 (antes) y del 22-01-2026 (después), a 20 m: rojo, infrarrojo cercano e
  infrarrojo de onda corta. Contiene datos modificados de Copernicus Sentinel (2025 y 2026).
- **Mapa de referencia:** Copernicus Emergency Management Service (© 2026 European Union), EMSR859.
- **División**, fijada antes de ver resultados: entrena y valida con el incendio del este (zona 03, 8.500 ha) y se
  prueba en Penco y Concepción (zona 04, 13.300 ha).
- **Comparación:** el índice dNBR, con el umbral elegido en el incendio de entrenamiento.

## Resultados

| En Penco y Concepción | IoU | Precisión | Exhaustividad | Superficie |
|---|---|---|---|---|
| **Red entrenada con FloRast** | 0,66 | 0,69 | 0,94 | 18.124 ha |
| Índice dNBR (umbral 0,17) | 0,65 | 0,68 | 0,94 | 18.449 ha |
| Copernicus (referencia) | — | — | — | 13.332 ha |

- **La red casi no supera al índice dNBR.** Los dos mapas son muy parecidos entre sí (IoU 0,88).
- **Encuentra el 94 % de lo que marcó Copernicus, pero marca 5.589 ha más.** En esa zona el dNBR mediano es 0,38
  (0,69 donde coinciden y 0,00 donde ninguno marca): hay cambio, aunque menor. Parte puede ser quema leve que
  Copernicus dejó fuera y parte, error de FloRast. Sin datos de terreno no se puede separar.
- En la franja de validación, del mismo incendio con que se entrenó, el IoU medio (fondo y quemado) fue 0,93; en
  Penco, 0,74.
- Entrenar tomó 24 minutos en CPU (20 épocas; quedó la 18) y segmentar Penco, 10 segundos.

**Límites**
- La referencia también se dibujó desde la imagen del 22 de enero, no en terreno: la prueba mide el acuerdo con
  Copernicus.
- Ese día el incendio seguía activo y había humo, así que no es la superficie final.
- Las dos zonas se delinearon con métodos distintos (una a mano y la otra semiautomática).

Corre en GitHub: `preparar.py`, `entrenar.py` y `graficar.py`. Las láminas y el mapa para QGIS quedan en
[`resultados/area_quemada_penco`](../../resultados/area_quemada_penco).
