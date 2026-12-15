"""Valida crudos, mantiene idempotencia y construye dimensión comercio."""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from .config import AMENITIES, SHOPS, ROOT, SOURCE
from .db import connect


def normalize(element, captured):
    if not isinstance(element, dict) or element.get('type') not in ('node', 'way', 'relation'):
        return None
    try:
        osm_id = int(element['id'])
        center = element.get('center') or element
        lat, lon = float(center['lat']), float(center['lon'])
        if not (-5.5 <= lat <= 2.0 and -82 <= lon <= -75):
            return None
        tags = element.get('tags') or {}
        category = tags.get('amenity') if tags.get('amenity') in AMENITIES else tags.get('shop')
        if category not in set(AMENITIES + SHOPS):
            return None
        city = element.get('_capture_city', '')
        if not city:
            return None
        t = element['type']
        return dict(osm_key=f'{t}/{osm_id}', osm_type=t, osm_id=osm_id,
            name=(tags.get('name') or '').strip(), category=category, city=city,
            lat=lat, lon=lon, has_name=int(bool(tags.get('name'))),
            has_opening_hours=int(bool(tags.get('opening_hours'))),
            has_website=int(bool(tags.get('website') or tags.get('contact:website'))),
            has_phone=int(bool(tags.get('phone') or tags.get('contact:phone'))),
            has_address=int(bool(tags.get('addr:street') or tags.get('addr:full'))),
            tags_count=len(tags), last_seen=captured, source_url=SOURCE)
    except (TypeError, ValueError, KeyError):
        return None


def import_capture(path, db_path=None):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    stamp = data.get('captured_at') or datetime.now(timezone.utc).isoformat()
    raw_elements = data['elements']
    valid = {}
    for el in raw_elements:
        obj = normalize(el, stamp)
        if obj:
            valid[obj['osm_key']] = obj
    if not valid:
        raise ValueError('No hay registros válidos para ingresar al datamart')
    kwargs = {'db_path': db_path} if db_path is not None else {}
    cn = connect(**kwargs)
    with cn:
        existing = cn.execute("SELECT id FROM capture_runs WHERE raw_path=? AND status IN ('captured', 'processed') ORDER BY id DESC LIMIT 1",
                             (str(Path(path).relative_to(ROOT)) if Path(path).is_relative_to(ROOT) else str(path),)).fetchone()
        if existing and cn.execute('SELECT count(*) FROM raw_records WHERE run_id=?', (existing['id'],)).fetchone()[0]:
            raise ValueError('Esta captura ya se procesó; vuelva a ejecutar el worker para una nueva captura')
        run_id = existing['id'] if existing else cn.execute(
            'INSERT INTO capture_runs(captured_at,source_url,status,raw_path,raw_count) VALUES(?,?,?,?,?)',
            (stamp, SOURCE, 'captured', str(path), len(raw_elements))).lastrowid
        for el in raw_elements:
            key = f"{el.get('type')}/{el.get('id')}"
            cn.execute('INSERT OR IGNORE INTO raw_records(run_id, osm_key, payload) VALUES(?,?,?)',
                       (run_id, key, json.dumps(el, ensure_ascii=False)))
        new, updated = 0, 0
        for row in valid.values():
            prior = cn.execute('SELECT first_seen FROM establishments WHERE osm_key=?', (row['osm_key'],)).fetchone()
            new += not bool(prior)
            updated += bool(prior)
            row['first_seen'] = prior['first_seen'] if prior else stamp
            keys = list(row)
            cn.execute(f'''INSERT INTO establishments({','.join(keys)}) VALUES({','.join('?' for _ in keys)})
                ON CONFLICT(osm_key) DO UPDATE SET {','.join(f'{key}=excluded.{key}' for key in keys if key != 'osm_key' and key != 'first_seen')}''',
                tuple(row.values()))
        cn.execute("UPDATE capture_runs SET status='processed', valid_count=?, new_count=?, updated_count=?, message=? WHERE id=?",
                   (len(valid), new, updated, f'Descartados o duplicados en captura: {len(raw_elements)-len(valid)}', run_id))
    total = cn.execute('SELECT COUNT(*) FROM establishments').fetchone()[0]
    cn.close()
    return dict(run_id=run_id, raw=len(raw_elements), valid=len(valid), new=new, updated=updated, total_unique=total)


def main():
    with connect() as cn:
        runs = cn.execute("SELECT id, raw_path FROM capture_runs WHERE status='captured' ORDER BY id").fetchall()
    if not runs:
        print('No hay capturas pendientes. Ejecute python -m src.scrape')
        return
    for r in runs:
        path = ROOT / r['raw_path']
        print(import_capture(path))

if __name__ == '__main__':
    main()
