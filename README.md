# BI: segmentación de comercios de Ecuador (proyecto académico)

**Estado:** el repositorio incluye datos reales de 3 capturas (15-dic-2026 UTC; la tercera se hizo durante el video), el datamart `data/datamart.sqlite` (15.341 comercios únicos), el modelo `models/kmeans_comercios.joblib` (k=2, silhouette 0,606, Davies-Bouldin 1,092) y el informe `docs/informe_tecnico.pdf`. Dashboard y app pueden abrirse sin volver a scrapear.

## Pregunta de negocio
¿Cómo agrupar establecimientos de Guayaquil, Quito y Cuenca según tipo, ciudad y completitud de su información pública para priorizar acciones de actualización de directorios y análisis de cobertura?

**Fuente dinámica:** https://overpass-turbo.eu/ (interfaz JavaScript). El worker abre la web con Playwright, introduce una consulta por URL y ejecuta `R`; captura la respuesta asíncrona JSON de la API a través del navegador. No suplanta credenciales, no esquiva CAPTCHA y no accede a datos privados. Fuente original: © OpenStreetMap contributors, licencia ODbL.

## Instalar en Windows
1. Instale Python 3.11 o 3.12, marcando **Add Python to PATH**. Descomprima la carpeta.
2. Abra PowerShell dentro de la carpeta.
3. Ejecute:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Si PowerShell impide activar, use CMD con `.venv\Scripts\activate.bat` o ejecute directamente `.venv\Scripts\python.exe`.

## Pipeline (orden obligatorio)
```powershell
python -m src.scrape --headed
python -m src.process
python -m src.scrape --headed
python -m src.process
python -m src.train
python -m pytest -q
python docs/generar_informe.py
```

**Importante:** dos ejecuciones del worker separadas y comprobación en tabla `capture_runs` de `new_count`/`updated_count`. No atribuya independencia a capturas repetidas: la clave `node/ID`, `way/ID` o `relation/ID` preserva una única entidad.

El worker realiza 3 consultas urbanas, secuenciales, con pausas de 12 segundos entre ciudades. No aumente la frecuencia indiscriminadamente. Si hay límites/errores o menos de 1.000 registros únicos, revise el alcance con el docente y amplíe zonas de manera responsable. La consulta inicial no garantiza el mínimo de 1.000.

## Ejecutar dashboard, API y app (3 terminales)
```powershell
python -m streamlit run src/dashboard.py
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
python -m streamlit run src/app.py --server.port 8502
```

Dashboard: http://localhost:8501  |  API: http://127.0.0.1:8000/docs  |  App: http://localhost:8502


## Esquema del datamart
- `capture_runs`: auditoría, fechas, conteos y fuente de cada extracción.
- `raw_records`: registro fuente íntegro y clave de entidad por corrida.
- `establishments`: una fila por entidad OSM; normalización y variables de clustering.
- `model_runs`: métricas, versión y ruta del modelo guardado.

Modelo independiente con K-Means (2–6 clusters), codificación OneHot y StandardScaler guardadas dentro de Pipeline. Evalúa silhouette y Davies-Bouldin sobre una muestra reproducible. **Sin accuracy ni falsos positivos**, porque no hay etiquetas de clase. Datos de entrenamiento >=1.000 únicos o aborta.

## Limitaciones importantes
1. La completitud de los campos puede variar por zona y la ausencia de un campo no implica que el comercio no tenga esa propiedad.
2. Los clusters identifican similitud en características publicadas, **no calidad, popularidad, ventas ni éxito comercial**.
3. Los OSM ways/relations usan centroides; no son la ubicación precisa de una entrada.
4. La fuente es comunitaria, puede cambiar, fallar o tener restricciones de tasa; respete condiciones del servidor.
5. El proyecto no guarda identidades o teléfonos personales: solo indicadores sobre presencia de campos públicos.
6. Entrenar de nuevo requiere `python -m src.train`; reiniciar la API tras entrenar para recargar el modelo en memoria.

## Evidencia de entrega
- Capturas de dos `python -m src.scrape --headed`, con consola e interfaz visible.
- `capture_runs` con 2+ corridas procesadas, y total único >=1000.
- Capturas del dashboard con filtros, calidad, actualización y gráficos.
- `artifacts/metricas.json` y `artifacts/perfiles_clusters.csv` generados con datos reales.
- `models/kmeans_comercios.joblib`, `/docs` y aplicación en 8502.
- `docs/informe_tecnico.pdf`: se regenera con `python docs/generar_informe.py`. Antes de entregar, complete `INTEGRANTES`, `VIDEO` y `REPOSITORIO` al inicio de ese script y vuelva a ejecutarlo.
- `docs/guion_video.md`: grabar y subir video público de 5 a 8 minutos.

## Comando rápido de comprobación SQLite
```powershell
python -c "import sqlite3; c=sqlite3.connect('data/datamart.sqlite'); print(c.execute('select id,status,valid_count,new_count,updated_count from capture_runs').fetchall()); print(c.execute('select count(*) from establishments').fetchone())"
```

## Referencias
- https://wiki.openstreetmap.org/wiki/Overpass_turbo/URL_Parameters
- https://wiki.openstreetmap.org/wiki/Overpass_API
- https://www.openstreetmap.org/copyright
