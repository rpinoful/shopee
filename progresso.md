# Progreso

## Resumen ejecutivo

**2026-12-16 · 0.3 · Recolección incremental y auditoría de datos.** La copia comenzó en `6bad75b` y se sincronizó por fast-forward con el último commit remoto observado de 0.2, `fe69c0f`. El catálogo original conserva 40 registros. El RSS oficial devuelve señales generales de búsqueda. La incorporación de un producto requiere verificación humana. La competencia de Shopee Video se evalúa como muestra observable.

## Entorno local

| Componente | Verificado |
|---|---|
| Windows | Windows 10 Home 22H2, build 19045.6466 |
| CPU y GPU | Ryzen 5 4600G, 6 núcleos y 12 procesadores lógicos, AMD Radeon integrada |
| Memoria y disco | 7,84 GB de RAM visible, 2,81 GB disponibles durante la medición; 15,9 GB libres en C: |
| Python | 3.13.7 funcional; 3.11.5 y 3.12.10 en pyenv. El lanzador comprueba candidatos sin modificar la configuración global |
| Herramientas | Git 2.51.0, Poetry 2.4.1, Node 24.19.0 y FFmpeg 8.1. Chrome, Edge y Firefox presentes |
| Pendiente | GitHub CLI, uv y Blender no se encontraron en las rutas comprobadas |

## Cambios y verificación

- Dos backups SQLite locales verificados con `PRAGMA integrity_check`; el primero contiene una revisión y 40 registros. Los respaldos quedan fuera de Git.
- Las tres pruebas de 0.2 pasaron en esta computadora. La 0.3 amplía las pruebas de persistencia, clasificación, migración, integridad y HTTP.
- El primer acceso real al RSS informó 10 búsquedas. La actualización posterior desde el dashboard registró 10 búsquedas, 5 nuevas y 0 candidatas. Se obtuvieron cero productos Shopee automatizados. El dashboard nuevo se probó en el puerto 8766 dado que el 8765 seguía ocupado por una instancia anterior.
- Se reparó el punto de inserción del panel y el lanzador de Windows. Se añadieron clasificación en `trends.py`, procesamiento incremental en `collection.py` y pruebas HTTP en `test_app.py`.
- No se instalaron paquetes ni se contrataron servicios. La matriz de fuentes registra el acceso público, los permisos y la evidencia disponible.

## Próximo hito

Validar en la app Shopee qué evidencia es observable como comprador y qué aporta el portal afiliado. Registrar por anuncio el alcance del muestreo, el recuento deduplicado y los períodos de ventas antes de mejorar puntuaciones o automatizar el conector. El historial de commits se consulta en Git.
