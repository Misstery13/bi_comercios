import os
import requests
import streamlit as st

st.set_page_config(page_title='Clasificador de comercios', page_icon='🏪')
st.title('¿A qué grupo pertenece un comercio?')
st.write('La aplicación consume un modelo guardado desde FastAPI. No entrena al consultar.')
url = os.getenv('API_URL', 'http://127.0.0.1:8000')
with st.form('comercio'):
    category = st.selectbox('Tipo de establecimiento', ['restaurant','cafe','fast_food','pharmacy','bank','fuel','supermarket','convenience'])
    city = st.selectbox('Ciudad', ['Guayaquil','Quito','Cuenca'])
    name = st.checkbox('Tiene nombre público', True)
    hours = st.checkbox('Tiene horario publicado')
    website = st.checkbox('Tiene sitio web')
    phone = st.checkbox('Tiene teléfono público')
    address = st.checkbox('Tiene dirección publicada')
    tags = st.number_input('Número de atributos OSM', min_value=0, max_value=1000, value=4)
    submit = st.form_submit_button('Consultar grupo')
if submit:
    payload = {'category':category, 'city':city, 'has_name':int(name),
               'has_opening_hours':int(hours), 'has_website':int(website),
               'has_phone':int(phone), 'has_address':int(address), 'tags_count':int(tags)}
    try:
        result = requests.post(url+'/cluster', json=payload, timeout=15)
        result.raise_for_status()
        data = result.json()
        st.success(f"El comercio pertenece al grupo {data['cluster']}")
        st.write(data['meaning'])
        if data.get('profile'):
            p = data['profile']
            st.write(f"Comercios en el grupo: **{p['n']:,}** · categoría dominante: **{p['categoria_dominante']}** "
                     f"({p['pct_categoria_dominante']:.0%}) · ciudad dominante: **{p['ciudad_dominante']}** "
                     f"({p['pct_ciudad_dominante']:.0%})")
            st.dataframe({'Campo': ['nombre', 'horario', 'sitio web', 'teléfono', 'dirección'],
                          '% del grupo con el campo': [round(p[c] * 100, 1) for c in
                              ['has_name', 'has_opening_hours', 'has_website', 'has_phone', 'has_address']]},
                         hide_index=True)
        st.caption(f"Modelo entrenado: {data['model_trained_at']}")
    except requests.RequestException as exc:
        st.error(f'Error al contactar FastAPI ({url}). Compruebe que el backend esté activo. {exc}')
st.caption('© OpenStreetMap contributors · ODbL. Las asignaciones son descriptivas, no puntuaciones de calidad.')
