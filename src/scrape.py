"""Worker: navega una web JS y captura su respuesta asíncrona real (sin evadir protecciones)."""
import argparse
import json
import time
from datetime import datetime, timezone
from urllib.parse import quote
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
from .config import AREAS, AMENITIES, SHOPS, RAW, SOURCE
from .db import connect


def query(area):
    s, w, n, e = area
    bbox = f'{s},{w},{n},{e}'
    a = '|'.join(AMENITIES)
    shops = '|'.join(SHOPS)
    return (f'[out:json][timeout:75];\n('
            f'nwr["amenity"~"^({a})$"]({bbox});'
            f'nwr["shop"~"^({shops})$"]({bbox});'
            f');\nout center;')


def capture_city(page, city, bbox):
    # Q=consulta dinámica, R=ejecutar al cargar. Documentación oficial de Overpass Turbo.
    url = SOURCE + '?Q=' + quote(query(bbox), safe='') + '&R'
    with page.expect_response(
        # El backend cambia de dominio (overpass-api.de, api.overpass-turbo.eu...): se reconoce por la ruta.
        lambda response: response.url.split('?')[0].endswith('/interpreter') and response.status == 200,
        timeout=180000,
    ) as pending:
        page.goto(url, wait_until='domcontentloaded', timeout=90000)
    response = pending.value
    response.finished()
    try:
        data = response.json()
    except Exception as exc:
        raise RuntimeError(f'La respuesta para {city} no contiene JSON Overpass') from exc
    if not isinstance(data, dict) or not isinstance(data.get('elements'), list):
        raise RuntimeError(f'No se obtuvo elements[] para {city}')
    return data['elements'], url


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cities', nargs='+', choices=AREAS.keys(), default=list(AREAS))
    parser.add_argument('--headed', action='store_true', help='Abrir navegador visible para video')
    parser.add_argument('--pause-seconds', type=int, default=12)
    args = parser.parse_args()
    captured = datetime.now(timezone.utc).isoformat()
    RAW.mkdir(parents=True, exist_ok=True)
    all_elements = []
    sources = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        page = browser.new_page(viewport={'width': 1280, 'height': 800})
        for index, city in enumerate(args.cities):
            try:
                elements, url = capture_city(page, city, AREAS[city])
                for obj in elements:
                    obj['_capture_city'] = city
                all_elements.extend(elements)
                sources[city] = url
                print(f'{city}: {len(elements)} elementos recibidos')
            except (PWTimeout, Exception) as exc:
                browser.close()
                raise RuntimeError(f'Fallo scraping {city}. Revise conexión/cuota pública: {exc}') from exc
            if index != len(args.cities) - 1:
                time.sleep(max(args.pause_seconds, 10))
        browser.close()
    if not all_elements:
        raise RuntimeError('Fuente vacía: no se ha registrado una captura satisfactoria')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    path = RAW / f'overpass_{stamp}.json'
    path.write_text(json.dumps({'captured_at': captured, 'sources': sources, 'elements': all_elements}, ensure_ascii=False), encoding='utf-8')
    with connect() as cn:
        cur = cn.execute('INSERT INTO capture_runs(captured_at,source_url,status,raw_path,raw_count,message) VALUES(?,?,?,?,?,?)',
                         (captured, SOURCE, 'captured', str(path.relative_to(path.parent.parent.parent)), len(all_elements), 'Pendiente de procesar'))
        run_id = cur.lastrowid
    print(f'RUN_ID={run_id} | RAW={path} | {len(all_elements)} observaciones crudas')
    print('Siguiente paso: python -m src.process')

if __name__ == '__main__':
    main()
