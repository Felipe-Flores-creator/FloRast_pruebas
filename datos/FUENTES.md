# De dónde vienen los datos

Todos son **reales**: los midieron un dron y un avión. Ninguno fue creado para la prueba.

## Vuelos de dron

Siete ortomosaicos a 5 cm por píxel del sector afectado por el incendio de febrero de 2024 en
Viña del Mar y Quilpué (Región de Valparaíso, Chile), volados el 6 y 7 de febrero de 2024. Se traslapan entre sí.

- **Fuente:** [OpenAerialMap](https://openaerialmap.org), subidos por Ariel López con WebODM.
- **Licencia:** [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).
- **Cambios:** ninguno salvo el nombre del archivo. Son los GeoTIFF originales (JPEG con máscara interna, EPSG:32719).

| Archivo | Título en OpenAerialMap | Tamaño en píxeles | Dónde está |
|---|---|---:|---|
| `vuelo_116.tif` | 116 | 6639 × 15355 | `tiles_dron/` |
| `vuelo_117.tif` | 117 | 8259 × 7873 | `tiles_dron/` |
| `vuelo_118.tif` | 118 | 5197 × 6473 | `tiles_dron/` |
| `vuelo_rosita_serrano.tif` | Rosita Serrano - 07-02-2024 | 4359 × 4452 | `tiles_dron/` |
| `vuelo_110.tif` | 110 | 16888 × 9817 | `python descargar_datos.py` |
| `vuelo_111.tif` | 111 | 11305 × 13910 | `python descargar_datos.py` |
| `vuelo_119.tif` | 119 | 17049 × 9891 | `python descargar_datos.py` |

## Nube LiDAR

`nube_lidar.laz`: 2.187.085 puntos clasificados de 400 × 400 m en Interlaken, Suiza (EPSG:2056).
No encontramos una nube chilena abierta y clasificada lista para usar.

- **Fuente:** ©swisstopo, [swissSURFACE3D](https://www.swisstopo.admin.ch/en/height-model-swisssurface3d),
  tesela `2632_1170` de 2022. [Uso libre citando la fuente](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices).
- **Cambios:** recortada con PDAL a 2632400–2632800 / 1170420–1170820 y comprimida a LAZ. Los puntos no se modificaron.
- **Clases:** 1 sin clasificar, 2 suelo, 3 vegetación, 6 edificios, 9 agua, 17 puentes.

## Zonas

`zonas_dron.geojson` y `zonas_lidar.geojson` no son datos medidos: son cuadrículas regulares de
100 × 100 m para calcular estadísticas por hectárea.
