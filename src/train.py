"""Entrenamiento independiente; nunca se ejecuta durante una inferencia."""
import json
from datetime import datetime, timezone
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, davies_bouldin_score
from sklearn.pipeline import Pipeline
from .config import MODELS, ARTIFACTS
from .db import connect
from .features import FEATURES, as_features, make_preprocessor


def main():
    with connect() as cn:
        df = pd.read_sql_query('SELECT * FROM establishments ORDER BY osm_key', cn)
    if len(df) < 1000:
        raise RuntimeError(f'Se necesitan >=1000 registros únicos reales. Datamart actual: {len(df)}. Amplíe áreas/fuente.')
    x = as_features(df)
    pre = make_preprocessor()
    transformed = pre.fit_transform(x)
    # Muestreo reproducible para métricas, sin matrices enormes cuando hay muchos puntos.
    rng = np.random.default_rng(42)
    sample = rng.choice(len(df), size=min(1500, len(df)), replace=False)
    evaluations = []
    for k in [2, 3, 4, 5, 6]:
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        lab = km.fit_predict(transformed)
        if len(set(lab[sample])) < 2:
            continue
        evaluations.append((k, silhouette_score(transformed[sample], lab[sample]),
                            davies_bouldin_score(transformed[sample], lab[sample])))
    if not evaluations:
        raise RuntimeError('No es posible distinguir al menos dos clusters en esta captura')
    best_k, silhouette, davies = sorted(evaluations, key=lambda v: (-v[1], v[2]))[0]
    pipeline = Pipeline([('preprocessor', make_preprocessor()),
                         ('model', KMeans(n_clusters=best_k, n_init=10, random_state=42))])
    labels = pipeline.fit_predict(x)
    MODELS.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    result = df[['osm_key', 'city', 'category']].copy()
    result['cluster'] = labels
    result.to_csv(ARTIFACTS / 'asignaciones_clusters.csv', index=False)
    profile = df.copy()
    profile['cluster'] = labels
    cols = ['has_name', 'has_opening_hours', 'has_website', 'has_phone', 'has_address', 'tags_count']
    groups = profile.groupby('cluster')
    profiles = groups[cols].mean().round(3)
    profiles['n'] = groups.size()
    for col, name in (('category', 'categoria'), ('city', 'ciudad')):
        profiles[f'{name}_dominante'] = groups[col].agg(lambda s: s.value_counts().index[0])
        profiles[f'pct_{name}_dominante'] = groups[col].agg(lambda s: round(s.value_counts(normalize=True).iloc[0], 3))
    profiles.to_csv(ARTIFACTS / 'perfiles_clusters.csv')
    out = MODELS / 'kmeans_comercios.joblib'
    # El perfil viaja con el modelo para que el backend explique el grupo asignado sin leer otros archivos.
    joblib.dump({'pipeline': pipeline, 'columns': FEATURES, 'trained_at': datetime.now(timezone.utc).isoformat(),
                 'n_records': len(df), 'n_clusters': best_k,
                 'profiles': profiles.reset_index().to_dict('records')}, out)
    metrics = {'n_records': len(df), 'n_clusters': int(best_k), 'silhouette': float(silhouette),
               'davies_bouldin': float(davies), 'all_k': [{'k': int(k), 'silhouette': float(s),
               'davies_bouldin': float(d)} for k,s,d in evaluations], 'sample_size': len(sample),
               'warning': 'Grupos descriptivos, no predicción causal ni valoración de calidad.'}
    (ARTIFACTS / 'metricas.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    with connect() as cn:
        cn.execute('INSERT INTO model_runs(trained_at,n_records,n_clusters,silhouette,davies_bouldin,model_path,status) VALUES(?,?,?,?,?,?,?)',
                   (datetime.now(timezone.utc).isoformat(), len(df), best_k, silhouette, davies, str(out), 'trained'))
        cn.commit()
    print(json.dumps(metrics, indent=2))
    print('Modelo guardado:', out)

if __name__ == '__main__':
    main()
