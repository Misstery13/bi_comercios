import json
import sqlite3
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # streamlit ejecuta el archivo como script
from src.config import DB, ARTIFACTS

st.set_page_config(page_title='BI | Comercios Ecuador', page_icon='📊', layout='wide')
st.title('Inteligencia de Negocios | Comercios de Ecuador')
st.caption('Fuente: © OpenStreetMap contributors (ODbL) · overpass-turbo.eu')
if not DB.exists():
    st.warning('Aún no hay datamart. Ejecute el worker y el procesamiento desde la terminal.')
    st.stop()
with sqlite3.connect(DB) as cn:
    data = pd.read_sql_query('SELECT * FROM establishments', cn)
    runs = pd.read_sql_query('SELECT * FROM capture_runs ORDER BY id DESC', cn)
    train = pd.read_sql_query('SELECT * FROM model_runs ORDER BY id DESC LIMIT 1', cn)
if data.empty:
    st.warning('No existen registros procesados. Ejecute python -m src.process.')
    st.stop()
left, middle, right, fourth = st.columns(4)
left.metric('Comercios únicos', f'{len(data):,}')
middle.metric('Capturas procesadas', int((runs.status == 'processed').sum()))
right.metric('Observaciones crudas acumuladas', f'{int(runs.raw_count.sum()):,}')
fourth.metric('Última captura (UTC)', str(runs.iloc[0].captured_at)[:19] if len(runs) else '—')
st.caption(f'Estado de la última corrida: {runs.iloc[0].status} · las capturas repetidas actualizan la misma '
           'entidad (clave osm_key), por eso los únicos no crecen al repetir el worker.')
if len(data) < 1000:
    st.error(f'No se alcanza el mínimo académico: {len(data)} / 1000. Amplíe el alcance antes de entrenar.')
cities = st.multiselect('Filtrar por ciudad', sorted(data.city.unique()), default=sorted(data.city.unique()))
selected = data[data.city.isin(cities)]
col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(px.bar(selected.groupby('category').size().reset_index(name='n').sort_values('n'),
                           x='n', y='category', orientation='h', title='Establecimientos por categoría'), use_container_width=True)
with col2:
    st.plotly_chart(px.bar(selected.groupby('city').size().reset_index(name='n'),
                           x='city', y='n', title='Registros por ciudad'), use_container_width=True)
st.subheader('Distribución geográfica')
st.map(selected[['lat','lon']].rename(columns={'lat':'latitude', 'lon':'longitude'}))
st.subheader('Calidad de información')
cols = ['has_name','has_opening_hours','has_website','has_phone','has_address']
quality = (selected[cols].mean() * 100).round(1).rename_axis('Campo').reset_index(name='Porcentaje presente')
q1, q2 = st.columns([1, 2])
q1.dataframe(quality, hide_index=True, use_container_width=True)
by_cat = (selected.groupby('category')[cols].mean() * 100).round(1)
q2.plotly_chart(px.imshow(by_cat, text_auto=True, aspect='auto', color_continuous_scale='Blues',
                          title='% de comercios con cada campo, por categoría'), use_container_width=True)
st.subheader('Historial de actualizaciones')
trend = runs.sort_values('id').melt(id_vars=['id', 'captured_at'], value_vars=['valid_count', 'new_count', 'updated_count'],
                                    var_name='indicador', value_name='registros')
st.plotly_chart(px.bar(trend, x='id', y='registros', color='indicador', barmode='group',
                       title='Registros válidos, nuevos y actualizados por corrida del worker'), use_container_width=True)
st.dataframe(runs[['id','captured_at','status','raw_count','valid_count','new_count','updated_count','message']], hide_index=True, use_container_width=True)
if len(train):
    st.subheader('Último entrenamiento (K-Means)')
    st.dataframe(train, hide_index=True, use_container_width=True)
    metrics = ARTIFACTS / 'metricas.json'
    if metrics.exists():
        all_k = pd.DataFrame(json.loads(metrics.read_text(encoding='utf-8'))['all_k'])
        m1, m2 = st.columns(2)
        m1.plotly_chart(px.line(all_k, x='k', y='silhouette', markers=True, title='Silhouette por k (mayor es mejor)'), use_container_width=True)
        m2.plotly_chart(px.line(all_k, x='k', y='davies_bouldin', markers=True, title='Davies-Bouldin por k (menor es mejor)'), use_container_width=True)
    profile = ARTIFACTS / 'perfiles_clusters.csv'
    if profile.exists():
        st.subheader('Perfiles de clusters')
        st.dataframe(pd.read_csv(profile), hide_index=True, use_container_width=True)
st.caption('Nota: la ausencia de etiquetas y la cobertura desigual de OSM pueden sesgar los perfiles.')
