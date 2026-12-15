"""Genera docs/informe_tecnico.pdf leyendo el datamart y los artefactos reales.
Uso: python docs/generar_informe.py   (después de scrape, process y train)
"""
import json
import sqlite3
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.config import ARTIFACTS, DB  # noqa: E402

# --- Completar antes de entregar ---
INTEGRANTES = 'Diana Melena y Jean Carlos'
VIDEO = 'https://drive.google.com/file/d/1zm-PtG6RcvmfZDMOMHFvowI1poRfpQrN/view?usp=sharing'
REPOSITORIO = 'https://github.com/Misstery13/bi_comercios'

OUT = ROOT / 'docs' / 'informe_tecnico.pdf'
FIGS = ROOT / 'docs' / 'figuras'
FIGS.mkdir(exist_ok=True)
FLAGS = ['has_name', 'has_opening_hours', 'has_website', 'has_phone', 'has_address']
LABELS = ['nombre', 'horario', 'sitio web', 'teléfono', 'dirección']

with sqlite3.connect(DB) as cn:
    est = pd.read_sql_query('SELECT * FROM establishments', cn)
    runs = pd.read_sql_query('SELECT * FROM capture_runs ORDER BY id', cn)
    raw_total = cn.execute('SELECT COUNT(*) FROM raw_records').fetchone()[0]
metrics = json.loads((ARTIFACTS / 'metricas.json').read_text(encoding='utf-8'))
profiles = pd.read_csv(ARTIFACTS / 'perfiles_clusters.csv')

# Figuras
ct = pd.crosstab(est.category, est.city)
ax = ct.loc[ct.sum(axis=1).sort_values().index].plot.barh(stacked=True, figsize=(7, 3.6))
ax.set_xlabel('establecimientos'); ax.set_ylabel(''); ax.set_title('Establecimientos por categoría y ciudad')
plt.tight_layout(); plt.savefig(FIGS / 'categorias.png', dpi=150); plt.close()

ax = (est[FLAGS].mean() * 100).set_axis(LABELS).plot.bar(figsize=(7, 3), color='#2b6cb0', rot=0)
ax.set_ylabel('% con el campo'); ax.set_title('Completitud de atributos públicos'); ax.set_ylim(0, 100)
plt.tight_layout(); plt.savefig(FIGS / 'completitud.png', dpi=150); plt.close()

allk = pd.DataFrame(metrics['all_k'])
fig, axes = plt.subplots(1, 2, figsize=(7, 2.8))
allk.plot(x='k', y='silhouette', marker='o', ax=axes[0], legend=False, title='Silhouette (mayor = mejor)')
allk.plot(x='k', y='davies_bouldin', marker='o', ax=axes[1], legend=False, color='#c05621', title='Davies-Bouldin (menor = mejor)')
plt.tight_layout(); plt.savefig(FIGS / 'seleccion_k.png', dpi=150); plt.close()

# Documento
ss = getSampleStyleSheet()
H, P = ss['Heading2'], ss['BodyText']
P.spaceAfter = 6


def table(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
                           ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                           ('FONTSIZE', (0, 0), (-1, -1), 8.5), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    return t


def fig(name, w=16):
    img = Image(str(FIGS / name)); ratio = img.imageHeight / img.imageWidth
    img.drawWidth, img.drawHeight = w * cm, w * cm * ratio
    return img


best = metrics['n_clusters']
s = [Paragraph('Segmentación de establecimientos comerciales de Ecuador', ss['Title']),
     Paragraph(f'Inteligencia de Negocios · Actividad integradora<br/>Integrantes: {INTEGRANTES}<br/>'
               f'Repositorio: {REPOSITORIO}<br/>Video: {VIDEO}', P),
     Paragraph('1. Pregunta, enfoque y decisión', H),
     Paragraph('¿Cómo agrupar los comercios de Guayaquil, Quito y Cuenca según la completitud de su información '
               'pública, su categoría y su ciudad, para decidir a cuáles priorizar en una campaña de actualización '
               'de un directorio comercial? No existe una etiqueta "correcta" por comercio, por lo que se elige '
               '<b>aprendizaje no supervisado (clustering con K-Means)</b>: es simple, rápido con 15 mil registros, '
               'interpretable por centroides y asigna nuevos comercios a un grupo, que es la operación que '
               'necesita la aplicación. Se descartó un modelo supervisado porque no hay variable objetivo real.', P),
     Paragraph('2. Fuente dinámica y worker', H),
     Paragraph('Fuente: <b>overpass-turbo.eu</b>, interfaz JavaScript sobre OpenStreetMap (© OpenStreetMap '
               'contributors, ODbL). La página no trae los datos en el HTML: al cargarla con los parámetros '
               '<i>Q</i> (consulta Overpass QL) y <i>R</i> (ejecutar), su JavaScript envía una petición asíncrona '
               'POST a <i>/interpreter</i> y dibuja el resultado en el mapa. El worker (<i>src/scrape.py</i>) abre '
               'la página con Playwright/Chromium, espera esa respuesta de red y guarda el JSON crudo en '
               '<i>data/raw/</i>. Consulta tres zonas urbanas en secuencia con pausas de 12 s, sin login, CAPTCHA '
               'ni evasión de límites. Cada corrida queda registrada en <i>capture_runs</i> con fecha UTC y fuente.', P),
     Paragraph('3. Arquitectura', H),
     Paragraph('overpass-turbo.eu (JS) → worker Playwright → JSON crudo (<i>data/raw</i>, tabla <i>raw_records</i>) → '
               'limpieza y validación (<i>src/process.py</i>) → datamart SQLite (<i>establishments</i>) → '
               '(a) dashboard Streamlit y (b) entrenamiento independiente <i>src/train.py</i> → '
               '<i>models/kmeans_comercios.joblib</i> → backend FastAPI (POST /cluster) → aplicación web Streamlit. '
               'El entrenamiento solo corre manualmente; la API carga el modelo una vez y no reentrena por consulta.', P),
     Paragraph('4. Actualización sin duplicados', H),
     Paragraph('La clave de entidad es <i>osm_key = tipo/id</i> (node/way/relation). Cada captura inserta sus crudos '
               'por corrida, pero en <i>establishments</i> hace UPSERT: si la clave existe solo actualiza atributos '
               'y <i>last_seen</i>, conservando <i>first_seen</i>. Así varias capturas del mismo comercio no se '
               'cuentan como casos independientes.', P),
     table([['Corrida', 'Captura (UTC)', 'Crudos', 'Válidos', 'Nuevos', 'Actualizados']] +
           [[r.id, r.captured_at[:19], f'{r.raw_count:,}', f'{r.valid_count:,}', f'{r.new_count:,}',
             f'{r.updated_count:,}'] for r in runs.itertuples()]),
     Spacer(1, 6),
     Paragraph(f'Resultado: {len(runs)} corridas, {raw_total:,} observaciones crudas acumuladas y '
               f'<b>{len(est):,} comercios únicos</b> (la segunda corrida no agregó duplicados).', P),
     Paragraph('5. Calidad y perfil de datos', H),
     Paragraph(f'Validaciones: tipo OSM válido, id entero, coordenadas dentro de Ecuador continental, categoría en '
               f'la lista objetivo, ciudad de captura presente. Registros finales: {len(est):,}; duplicados por '
               f'osm_key: {int(est.osm_key.duplicated().sum())}; nulos en columnas del modelo: '
               f'{int(est[FLAGS + ["category", "city", "tags_count"]].isna().sum().sum())}. Tipos: '
               + ', '.join(f'{k} {v:,}' for k, v in est.osm_type.value_counts().items()) +
               f' (ways/relations usan su centroide). Atributos por comercio: mediana {est.tags_count.median():.0f}, '
               f'máximo {est.tags_count.max()}. Ciudades: '
               + ', '.join(f'{k} {v:,}' for k, v in est.city.value_counts().items()) + '.', P),
     fig('categorias.png', 14), fig('completitud.png', 14),
     Paragraph('Los campos de contacto casi no existen (sitio web '
               f'{est.has_website.mean():.1%}, teléfono {est.has_phone.mean():.1%}) y solo '
               f'{est.has_opening_hours.mean():.1%} publica horario: esa es justamente la brecha que interesa a la decisión.', P),
     Paragraph('6. Modelo', H),
     Paragraph('Variables: categoría y ciudad (OneHotEncoder) y cinco indicadores de presencia de campos más el número '
               'de etiquetas (StandardScaler), dentro de un único Pipeline de scikit-learn. No se usan nombres, ids ni '
               'fechas. Se probaron k = 2…6 (n_init=10, random_state=42), evaluando silhouette y Davies-Bouldin sobre '
               f'una muestra fija de {metrics["sample_size"]} registros; se elige el mayor silhouette y se desempata '
               'con Davies-Bouldin. No se reporta accuracy ni falsos positivos porque no hay etiquetas reales.', P),
     table([['k', 'Silhouette', 'Davies-Bouldin']] +
           [[r.k, f'{r.silhouette:.3f}', f'{r.davies_bouldin:.3f}'] for r in allk.itertuples()]),
     fig('seleccion_k.png', 14),
     Paragraph(f'Seleccionado: <b>k = {best}</b>, silhouette {metrics["silhouette"]:.3f}, Davies-Bouldin '
               f'{metrics["davies_bouldin"]:.3f}. k = 6 tiene mejor Davies-Bouldin '
               f'({allk.davies_bouldin.min():.3f}) pero un silhouette mucho menor; además, dos grupos dan una '
               'decisión directa (a quién actualizar primero).', P),
     Paragraph('7. Interpretación de los grupos', H),
     table([['Cluster', 'n', 'nombre', 'horario', 'web', 'teléfono', 'dirección', 'etiquetas', 'categoría dom.', 'ciudad dom.']] +
           [[int(r.cluster), f'{int(r.n):,}', f'{r.has_name:.0%}', f'{r.has_opening_hours:.0%}', f'{r.has_website:.0%}',
             f'{r.has_phone:.0%}', f'{r.has_address:.0%}', f'{r.tags_count:.1f}',
             f'{r.categoria_dominante} ({r.pct_categoria_dominante:.0%})', f'{r.ciudad_dominante} ({r.pct_ciudad_dominante:.0%})']
            for r in profiles.itertuples()]),
     Spacer(1, 6)]
low, high = profiles.sort_values('tags_count').iloc[0], profiles.sort_values('tags_count').iloc[-1]
s += [Paragraph(f'<b>Cluster {int(low.cluster)} — ficha básica</b> ({int(low.n):,} comercios, '
                f'{low.n / len(est):.0%}): casi todos tienen nombre, pero sin teléfono ni web y pocos con horario. '
                f'<b>Decisión:</b> es la lista prioritaria para una campaña de actualización (llamadas, visitas o '
                f'invitación a completar su ficha).', P),
      Paragraph(f'<b>Cluster {int(high.cluster)} — ficha completa</b> ({int(high.n):,} comercios): '
                f'{high.has_phone:.0%} con teléfono, {high.has_opening_hours:.0%} con horario y '
                f'{high.has_website:.0%} con web. <b>Decisión:</b> listos para publicarse en un directorio y '
                f'útiles como referencia del nivel de información esperado.', P),
      Paragraph('La mezcla de ciudades es casi igual en ambos grupos; en el de ficha completa pesan más los '
                'restaurantes y menos las tiendas de conveniencia y farmacias. La segmentación separa sobre todo por '
                'completitud de la información, no por ciudad.', P),
      Paragraph('8. Persistencia e integración', H),
      Paragraph('<i>models/kmeans_comercios.joblib</i> guarda el Pipeline completo (codificación, escalado y '
                'K-Means), la fecha de entrenamiento y los perfiles de los grupos. El backend FastAPI '
                '(<i>src/api.py</i>) lo carga al primer uso y expone <i>GET /health</i> y <i>POST /cluster</i>, que '
                'devuelve el grupo y su perfil. La aplicación (<i>src/app.py</i>) envía el formulario a esa API y '
                'muestra el resultado. El test <i>test_backend_loads_saved_model</i> verifica que el backend carga '
                'el archivo guardado y responde.', P),
      Paragraph('9. Limitaciones', H),
      Paragraph('• OpenStreetMap es colaborativo: que falte un campo no significa que el comercio no tenga teléfono '
                'u horario, solo que no está publicado. • La separación de k = 2 está muy influida por la presencia de '
                'teléfono y web, y los grupos son desbalanceados (95 % / 5 %), lo que eleva el silhouette. '
                '• Los grupos describen información publicada; no miden calidad, ventas ni popularidad. '
                '• Las dos capturas se tomaron con minutos de diferencia, así que demuestran la deduplicación pero '
                'no cambios reales en el tiempo. • La cobertura depende de la actividad de mapeo en cada ciudad y de '
                'la disponibilidad y cuotas del servidor público de Overpass.', P)]

SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                  topMargin=1.8 * cm, bottomMargin=1.8 * cm, title='Informe técnico - BI comercios Ecuador').build(s)
print('Informe generado:', OUT)
