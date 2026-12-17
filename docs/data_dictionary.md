# Diccionario de datos

| Tabla | Identidad | Significado |
|---|---|---|
| `revisions` | ID de revisión | Copia completa del catálogo en cada guardado |
| `observations` | ID local, día y fuente | Ventas declaradas de siete días y videos únicos observados. Si falta un recuento, puede faltar el registro |
| `trends` | título y fecha publicada UTC | Último volumen textual aproximado del RSS y hora de recepción |
| `collection_runs` | ID de ejecución | Fuente, inicio/fin UTC, estado, duración, conteos y diagnóstico |
| `trend_sightings` | ejecución, título y fecha publicada | Tráfico textual recibido por ejecución firmemente registrada |

En el catálogo `origin` identifica la señal que originó el candidato y `source` identifica la evidencia de Shopee. La muestra de Sendyx conserva su fecha histórica.
