# Guion del video — Segmentación de comercios de Ecuador

**Presentadores:** Diana y Jean Carlos · **Duración objetivo:** 7:00 (límite 5–8 min)
**Regla del video:** se muestra el sistema funcionando en pantalla; las diapositivas solo se usan en la escena 1 (máx. 40 s).

---

## Antes de grabar (checklist)

> **Atajo:** doble clic en `ABRIR_TERMINALES.bat` abre Windows Terminal con las 4 pestañas ya listas
> (1 worker con el entorno activado; 2, 3 y 4 con dashboard, API y app corriendo). Si lo usan, salten los 4 primeros puntos.

- [ ] Abrir **4 terminales PowerShell** en la carpeta del proyecto y activar el entorno en cada una:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- [ ] **Terminal 2** — dejar corriendo el dashboard: `python -m streamlit run src/dashboard.py`
- [ ] **Terminal 3** — dejar corriendo la API: `python -m uvicorn src.api:app --host 127.0.0.1 --port 8000`
- [ ] **Terminal 4** — dejar corriendo la app: `python -m streamlit run src/app.py --server.port 8502`
- [ ] Pestañas del navegador abiertas en este orden:
  1. Diapositiva de arquitectura (o `README.md`)
  2. https://overpass-turbo.eu/
  3. http://localhost:8501 (dashboard)
  4. http://127.0.0.1:8000/docs (Swagger de la API)
  5. http://localhost:8502 (app)
- [ ] Explorador de archivos abierto en la carpeta del proyecto (para mostrar `data/raw` y `models/`).
- [ ] VS Code abierto con `src/scrape.py`, `src/process.py` y `src/train.py`.
- [ ] Letra de la terminal grande (Ctrl + rueda) y notificaciones del sistema desactivadas.
- [ ] Probar el micrófono de los dos. Quien no habla, silencia el micrófono.
- [ ] **Ensayar una vez completo con cronómetro.** El scraping tarda ~1 min: durante la espera se habla (ver escena 2).

> **Reparto:** Diana conduce las escenas 1, 2, 3 y 8. Jean Carlos conduce las escenas 4, 5, 6 y 7.
> Quien conduce comparte pantalla y maneja el teclado; el otro completa con una frase.

---

## Escena 1 · Problema, pregunta y arquitectura — 0:00 a 0:40 (Diana)

**Pantalla:** diapositiva o README con el diagrama de arquitectura.

**Diana:**
> "Hola, somos Diana y Jean Carlos. Nuestro proyecto responde a esta pregunta: ¿cómo agrupar los comercios de Guayaquil, Quito y Cuenca según qué tan completa es su información pública, para decidir a cuáles priorizar en una campaña de actualización de un directorio comercial?
> Como no existe una respuesta correcta por comercio, elegimos aprendizaje **no supervisado: clustering con K-Means**."

**Jean Carlos:**
> "La arquitectura es: una fuente web dinámica, un worker de scraping, datos crudos, limpieza y validación, un datamart en SQLite, y de ahí salen dos caminos: el dashboard, y un entrenamiento separado que guarda el modelo. Un backend FastAPI carga ese modelo y una aplicación web lo consume."

---

## Escena 2 · Fuente dinámica y worker en ejecución — 0:40 a 2:00 (Diana)

**Pantalla:** pestaña https://overpass-turbo.eu/.

**Diana:**
> "La fuente es Overpass Turbo, que muestra datos de OpenStreetMap. Es dinámica: el HTML no trae los datos. Al ejecutar una consulta, el JavaScript de la página hace una petición asíncrona al servidor y recién ahí dibuja los resultados en el mapa."

**Acción:** abrir DevTools (F12) → pestaña **Network** → presionar **Ejecutar** en la página → señalar la petición `interpreter`.

> "Aquí se ve: la petición POST a `/interpreter` aparece después de cargar la página. Esa respuesta es la que captura nuestro worker."

**Acción:** pasar a la Terminal 1 y ejecutar (con navegador visible):
```powershell
python -m src.scrape --headed
```

**Diana (mientras se abre Chromium y carga cada ciudad):**
> "El worker usa Playwright: abre un navegador real, carga la página con la consulta, espera la respuesta de red y guarda el JSON crudo. Consulta las tres ciudades una por una, con pausas de 12 segundos para respetar el servidor público. No hay login, ni CAPTCHA, ni evasión de protecciones."

**Jean Carlos (relleno si aún no termina):**
> "Cada corrida se registra con su fecha UTC y la fuente, así sabemos de dónde y cuándo viene cada dato."

**Acción:** al terminar, señalar en la terminal las líneas `Guayaquil: … / Quito: … / Cuenca: …` y `RUN_ID=…`.
Abrir la carpeta `data/raw` y mostrar los archivos `overpass_*.json` (uno por corrida).

---

## Escena 3 · Actualización sin duplicados y datamart — 2:00 a 3:00 (Diana)

**Acción (Terminal 1):**
```powershell
python -m src.process
```

**Diana (señalando la salida):**
> "Esta es la tercera corrida. Llegaron más de 15 mil registros, pero **nuevos: 0** y todos aparecen como **actualizados**. El total único sigue en 15.341. No se duplica nada."

**Acción:** mostrar el historial de corridas:
```powershell
python -c "import sqlite3; c=sqlite3.connect('data/datamart.sqlite'); [print(r) for r in c.execute('select id,captured_at,status,raw_count,valid_count,new_count,updated_count from capture_runs')]; print('Unicos:', c.execute('select count(*) from establishments').fetchone()[0])"
```

**Diana:**
> "La clave de cada comercio es el tipo y el id de OpenStreetMap, por ejemplo `node/123`. Si el comercio ya existe, se actualizan sus atributos y su `last_seen`, y se conserva su `first_seen`. Así una misma entidad capturada varias veces no cuenta como casos independientes."

**Acción:** en VS Code, mostrar 5 segundos `src/process.py` en la función `normalize` (validaciones) y el `ON CONFLICT(osm_key) DO UPDATE`.

**Jean Carlos:**
> "Validamos el tipo de elemento, que el id sea entero, que las coordenadas estén dentro del Ecuador continental y que la categoría sea una de las ocho que analizamos. El datamart tiene cuatro tablas: corridas de captura, registros crudos, establecimientos y entrenamientos del modelo. Quedamos con 15.341 comercios únicos, sin duplicados ni nulos."

---

## Escena 4 · Dashboard — 3:00 a 4:10 (Jean Carlos)

**Pantalla:** http://localhost:8501 → presionar **R** para recargar y que tome la corrida nueva.

**Jean Carlos (recorriendo de arriba hacia abajo):**
> "El dashboard consulta directamente el datamart. Arriba están el **volumen**: 15.341 comercios únicos, las capturas procesadas, las observaciones crudas acumuladas y la **fecha de la última actualización**."

**Acción:** quitar **Cuenca** del filtro de ciudad y volver a ponerla.
> "Se puede filtrar por ciudad. Restaurantes, tiendas de conveniencia y farmacias son las categorías más frecuentes, y Quito concentra la mitad de los registros."

**Acción:** bajar al mapa y a **Calidad de información**.
> "Lo más importante para nuestra decisión es la calidad: el 94 % tiene nombre, pero solo el 14 % publica horario, el 4 % teléfono y el 2 % sitio web. Este mapa de calor lo muestra por categoría."

**Acción:** bajar a **Historial de actualizaciones**.
> "Este gráfico muestra cada corrida del worker: la primera trajo todos como nuevos y las siguientes solo actualizaron."

---

## Escena 5 · Entrenamiento y validación del modelo — 4:10 a 5:20 (Jean Carlos)

**Acción (Terminal 1):**
```powershell
python -m src.train
```

**Jean Carlos (mientras corre, ~10 s):**
> "El entrenamiento es un proceso separado: se ejecuta a mano, no cada vez que alguien consulta. Lee los datos procesados del datamart. Las variables son la categoría y la ciudad con One-Hot, y cinco indicadores de si el comercio tiene nombre, horario, web, teléfono y dirección, más el número de etiquetas, estandarizados. No usamos nombres ni ids."

**Acción:** señalar en la salida la lista `all_k`.
> "Probamos k de 2 a 6. Como no hay etiquetas reales, **no usamos accuracy ni matriz de confusión**: evaluamos la separación con silhouette, donde mayor es mejor, y Davies-Bouldin, donde menor es mejor. Ganó **k = 2, con silhouette 0,61 y Davies-Bouldin 1,09**."

**Acción:** volver al dashboard, recargar y bajar a **Último entrenamiento**, los gráficos por k y **Perfiles de clusters**.

**Diana:**
> "Y así se interpretan. El **cluster 0**, con el 95 % de los comercios, es la **ficha básica**: tienen nombre, pero 0 % teléfono, 0 % web y solo 12 % horario. El **cluster 1**, con 727 comercios, es la **ficha completa**: 86 % con teléfono, 68 % con horario y 39 % con web.
> La decisión es clara: el cluster 0 es la lista prioritaria para una campaña de actualización, y el cluster 1 sirve como referencia y ya está listo para publicarse."

---

## Escena 6 · Modelo guardado y backend — 5:20 a 6:00 (Jean Carlos)

**Acción:** en el explorador abrir `models/` y señalar `kmeans_comercios.joblib` (fecha de modificación de hoy).

**Jean Carlos:**
> "El modelo se guarda en este archivo joblib. Incluye el pipeline completo: la codificación, el escalado y K-Means, para que una consulta nueva se transforme exactamente igual que en el entrenamiento."

**Acción:** reiniciar la API para que cargue el modelo recién entrenado: en la Terminal 3, **Ctrl + C** y volver a ejecutar
```powershell
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

**Acción:** pestaña http://127.0.0.1:8000/docs → `GET /health` → **Try it out → Execute** → señalar `"model_ready": true`.
Luego `POST /cluster` → **Try it out** → dejar el ejemplo → **Execute** → señalar `cluster` y `profile`.

> "El backend FastAPI carga el modelo guardado y ofrece la operación `/cluster`, que devuelve el grupo asignado y su perfil."

---

## Escena 7 · Aplicación consumiendo el modelo — 6:00 a 6:35 (Jean Carlos)

**Pantalla:** http://localhost:8502.

**Caso 1 — comercio con poca información.** Farmacia, Quito, solo marcar *Tiene nombre público*, atributos = 3 → **Consultar grupo**.

**Jean Carlos:**
> "Una farmacia que solo tiene su nombre cae en el **grupo 0**, ficha básica: habría que contactarla para completar sus datos."

**Caso 2 — comercio completo.** Restaurante, Cuenca, marcar todas las casillas, atributos = 10 → **Consultar grupo**.
> "Un restaurante con horario, web, teléfono y dirección cae en el **grupo 1**. La app no entrena nada: envía el formulario a la API y muestra la respuesta del modelo guardado."

---

## Escena 8 · Limitación y cierre — 6:35 a 7:00 (Diana)

**Pantalla:** el dashboard en la sección de perfiles, o la sección 9 del informe PDF.

**Diana:**
> "Una limitación importante del modelo: los grupos están **muy desbalanceados, 95 % contra 5 %**, y la separación depende sobre todo de si hay teléfono y web, lo que infla el silhouette. Además, en OpenStreetMap que falte un dato no significa que el comercio no lo tenga, solo que no está publicado. Por eso los grupos describen información publicada, no la calidad ni las ventas del negocio."

**Jean Carlos:**
> "El código, las instrucciones, el datamart, el modelo y el informe técnico están en el repositorio. Gracias."

---

## Cobertura de lo que pide la actividad

| Requisito del video / rúbrica | Escena |
|---|---|
| Fuente dinámica (carga asíncrona por JavaScript) | 2 |
| Worker en ejecución | 2 |
| Actualización sin duplicar registros | 3 (y 4, historial) |
| Datos procesados en el datamart, fuente y fecha | 3 |
| Dashboard con volumen y fecha de actualización | 4 |
| Enfoque de aprendizaje, justificación y entrenamiento separado | 1, 5 |
| Métricas apropiadas (silhouette, Davies-Bouldin, sin accuracy) | 5 |
| Interpretación de los grupos y decisión | 5 |
| Modelo guardado | 6 |
| Backend que carga el modelo | 6 |
| Aplicación consumiéndolo | 7 |
| Cierre con una limitación del modelo | 8 |

## Después de grabar

1. Subir a YouTube como **Público** o **No listado** (nunca *Privado*) o a Drive con "Cualquier persona con el enlace".
2. Abrir el enlace en una ventana de incógnito para comprobar que se ve sin iniciar sesión.
3. Pegar el enlace en `VIDEO = ...` al inicio de `docs/generar_informe.py` y volver a ejecutar `python docs/generar_informe.py`.

> Si la escena 2 o 3 da números distintos (OpenStreetMap cambia), digan los que aparezcan en pantalla; no lean los de este guion de memoria.
