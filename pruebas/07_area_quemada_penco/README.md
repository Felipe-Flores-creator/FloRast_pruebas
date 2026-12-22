# Prueba 07: área quemada en el incendio de Penco (enero de 2026)

**Pregunta:** una red entrenada con FloRast en otro incendio, ¿mapea bien el de Penco y Concepción, que nunca vio?

- **Imágenes:** Sentinel-2 L2A del 28-12-2025 (antes) y del 22-01-2026 (después), a 20 m: rojo, infrarrojo cercano e
  infrarrojo de onda corta. Contiene datos modificados de Copernicus Sentinel (2025 y 2026).
- **Mapa de referencia:** Copernicus Emergency Management Service (© 2026 European Union), EMSR859.
- **División**, fijada antes de ver resultados: entrena y valida con el incendio del este (zona 03, 8.500 ha) y se
  prueba en Penco y Concepción (zona 04, 13.300 ha).
- **Comparación:** el índice dNBR, con el umbral elegido en el incendio de entrenamiento.

**Límites**
- La referencia también se dibujó desde la imagen del 22 de enero, no en terreno: la prueba mide el acuerdo con
  Copernicus.
- Ese día el incendio seguía activo y había humo, así que no es la superficie final.
- Las dos zonas se delinearon con métodos distintos (una a mano y la otra semiautomática).

Corre en GitHub: `preparar.py`, `entrenar.py` y `graficar.py`. Las láminas y el mapa para QGIS quedan en
[`resultados/area_quemada_penco`](../../resultados/area_quemada_penco).
