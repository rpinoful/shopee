# Pruebas

`python -m unittest -v` usa SQLite temporal y RSS sintético. Comprueba clasificación, deduplicación, cambios de tráfico, registro de errores, migración, conservación del histórico, origen HTTP y conflicto de revisión.

La integración real se comprueba con el RSS público en el equipo local y la interfaz desde el navegador. Para probar cambios con datos sintéticos sin alterar el archivo real usa `--db` con una ubicación temporal.
