# Arquitectura

Python, SQLite y HTML sin dependencias externas. `trends.py` lee y clasifica el RSS. `collection.py` registra ejecuciones, realiza la migración aditiva y mantiene las observaciones por corrida. `market.py` procesa observaciones comerciales y genera el panel. `app.py` ofrece HTTP sobre loopback y controla revisiones en transacciones SQLite. `Radar.html` es la interfaz y también admite modo independiente.

El colector reutiliza una respuesta exitosa durante cinco minutos. El control de concurrencia vive en SQLite para coordinar el servidor y la CLI. Una ejecución interrumpida se recupera en el próximo intento transcurridos cinco minutos. Cada solicitud abre su propia conexión. `evidence.py` valida las mediciones de Shopee y registra un archivo incremental por huella del contenido dentro de la transacción del guardado. La migración 2 conserva las tablas y revisiones previas.
