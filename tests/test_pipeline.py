import json
from pathlib import Path
from src.db import connect
from src.process import normalize, import_capture


def example(osm_id):
    return {'type':'node', 'id':osm_id, 'lat':-2.9, 'lon':-79.0, '_capture_city':'Cuenca',
            'tags':{'amenity':'cafe','name':'Café de prueba','opening_hours':'Mo-Fr 09:00-18:00'}}

def test_normalize():
    item = normalize(example(42), '2026-01-01T00:00:00Z')
    assert item['osm_key']=='node/42'
    assert item['has_opening_hours']==1
    assert normalize({'id':44}, 'x') is None

def test_idempotent_two_distinct_captures(tmp_path):
    db = tmp_path/'test.sqlite'
    one = tmp_path/'one.json'
    two = tmp_path/'two.json'
    payload = {'captured_at':'2026-01-01T00:00:00Z', 'elements':[example(42),example(43),example(42)]}
    one.write_text(json.dumps(payload), encoding='utf-8')
    first = import_capture(one, db_path=db)
    assert first['valid']==2 and first['new']==2 and first['total_unique']==2
    payload['captured_at']='2026-01-02T00:00:00Z'
    two.write_text(json.dumps(payload), encoding='utf-8')
    second = import_capture(two, db_path=db)
    assert second['new']==0 and second['updated']==2 and second['total_unique']==2
    with connect(db) as cn:
        assert cn.execute('SELECT COUNT(*) FROM capture_runs').fetchone()[0] == 2


def test_backend_loads_saved_model():
    import pytest
    from src.api import MODELS, Commerce, cluster
    if not (MODELS / 'kmeans_comercios.joblib').exists():
        pytest.skip('Modelo no entrenado todavía')
    out = cluster(Commerce(category='cafe', city='Cuenca'))
    assert out['profile']['cluster'] == out['cluster']
