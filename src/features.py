"""Features reproducibles: categoría, ciudad y completitud de metadatos.
No incluye OSM id, fechas ni nombres: evita aprender identificadores arbitrarios.
"""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CATEGORICAL = ['category', 'city']
NUMERIC = ['has_name', 'has_opening_hours', 'has_website', 'has_phone', 'has_address', 'tags_count']
FEATURES = CATEGORICAL + NUMERIC

def make_preprocessor():
    return ColumnTransformer([
        ('categorical', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL),
        ('numerical', StandardScaler(), NUMERIC),
    ])

def as_features(frame):
    missing = set(FEATURES) - set(frame.columns)
    if missing:
        raise ValueError(f'Faltan características: {sorted(missing)}')
    out = frame[FEATURES].copy()
    for col in NUMERIC:
        out[col] = pd.to_numeric(out[col], errors='raise')
    return out
