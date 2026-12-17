# Radar Brasil · Affiliate Market Intelligence

Radar local para investigar oportunidades de afiliación en Shopee Brasil. La versión 0.3.1 recoge búsquedas de Google Trends Brasil, sugiere candidatos y registra la evidencia comercial y audiovisual de Shopee.

Abre el dashboard con `Iniciar.cmd` o `python app.py`. Requiere Python 3.10 o posterior y usa su biblioteca estándar. El servidor se abre en [127.0.0.1:8765](http://127.0.0.1:8765/) por defecto. Puedes seleccionar otro puerto con `--port` si ya existe una instancia. Ctrl+C detiene el servidor.

- **Atualizar inteligência de mercado** consulta el RSS, registra la ejecución y actualiza el panel. Reutiliza una respuesta exitosa durante cinco minutos.
- **Pesquisar produto** abre una ficha editable desde una búsqueda clasificada. Confirma el anuncio equivalente antes de decidir si vale la pena producir.
- **Importar tabela da Shopee** actualiza anuncios por ID. Las columnas de alcance, creadores y fuente de la muestra son opcionales. El ranking exige una muestra de videos documentada y ventas exactas de siete días. Puedes registrar en la ficha períodos distintos, redondeos y superficies inaccesibles.
- **Salvar cópia**, **Restaurar** y **Exportar CSV** administran datos del catálogo. Un backup completo de SQLite conserva además tendencias, observaciones y corridas.

`Radar.html` también funciona sin servidor y guarda el catálogo en el navegador. Ese modo incluye la muestra histórica Sendyx de diciembre de 2026. Una instalación nueva del servidor SQLite empieza con el catálogo vacío. Los datos y revisiones de versiones previas siguen disponibles en una base existente.

`python app.py --refresh` ejecuta la misma colecta y devuelve JSON. `python -m unittest -v` ejecuta las pruebas locales. Consulta [el progreso](progresso.md), [las fuentes](docs/data_sources.md) y [la metodología](docs/methodology.md).
