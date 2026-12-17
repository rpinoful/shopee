# shopee
Python 3.10+ sin paquetes adicionales. Ejecuta Iniciar.cmd o python app.py. Abre http://127.0.0.1:8765 y mantén la terminal abierta. Ctrl+C detiene el servidor.
Cada guardado conserva una revisión completa en radar.sqlite junto al programa. Mantén la carpeta privada. Para migrar desde Radar.html usa Salvar cópia y Restaurar. El modo HTML independiente guarda en el navegador.
Muestra Sendyx del 16/12/2026. Revisión manual de Shopee e importación por tabla. Sin scraping recurrente ni publicación de videos.

## Versión 0.2
Usa Iniciar.cmd para habilitar el panel analítico. Actualizar Google Trends BR consulta el RSS público de búsquedas generales de Brasil. Para ejecutarlo sin interfaz, usa python app.py --refresh, también desde el Programador de tareas. No se instala ninguna tarea. La lista conserva hasta 50 resultados recientes visibles. Dos palabras comunes sugieren una coincidencia que requiere revisión.

Los 40 anuncios iniciales son una muestra histórica, no un feed en vivo. Las ventas de Shopee, vídeos únicos, URL y comentarios requieren revisión manual. Para importar varias filas usa Importar tabela da Shopee. El top muestra anuncios, no modelos únicos. Los recuentos son declarados por el usuario. La comparación semanal requiere dos registros de la misma URL e ID separados por siete días. No mezcles copias de proyectos distintos. Las búsquedas de Google no modifican el ranking. Sin API de pago ni descarga de videos.

Pruebas con python -m unittest test_market
