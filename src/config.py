from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / 'data' / 'datamart.sqlite'
RAW = ROOT / 'data' / 'raw'
MODELS = ROOT / 'models'
ARTIFACTS = ROOT / 'artifacts'
SOURCE = 'https://overpass-turbo.eu/'
# South, west, north, east. Consultas de escala urbana para no saturar servidores públicos.
AREAS = {
    'Guayaquil': (-2.35, -80.07, -1.98, -79.75),
    'Quito': (-0.38, -78.65, 0.06, -78.39),
    'Cuenca': (-3.10, -79.14, -2.79, -78.88),
}
AMENITIES = ('restaurant', 'cafe', 'fast_food', 'pharmacy', 'bank', 'fuel')
SHOPS = ('supermarket', 'convenience')
