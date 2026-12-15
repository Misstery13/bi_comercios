import sqlite3
from .config import DB

DDL = '''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS capture_runs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, captured_at TEXT NOT NULL,
 source_url TEXT NOT NULL, status TEXT NOT NULL, raw_path TEXT,
 raw_count INTEGER DEFAULT 0, valid_count INTEGER DEFAULT 0,
 new_count INTEGER DEFAULT 0, updated_count INTEGER DEFAULT 0,
 message TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS raw_records (
 run_id INTEGER NOT NULL REFERENCES capture_runs(id),
 osm_key TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(run_id, osm_key)
);
CREATE TABLE IF NOT EXISTS establishments (
 osm_key TEXT PRIMARY KEY, osm_type TEXT NOT NULL, osm_id INTEGER NOT NULL,
 name TEXT, category TEXT NOT NULL, city TEXT NOT NULL,
 lat REAL NOT NULL, lon REAL NOT NULL, has_name INTEGER NOT NULL,
 has_opening_hours INTEGER NOT NULL, has_website INTEGER NOT NULL,
 has_phone INTEGER NOT NULL, has_address INTEGER NOT NULL,
 tags_count INTEGER NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
 source_url TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_est_city ON establishments(city);
CREATE INDEX IF NOT EXISTS idx_est_cat ON establishments(category);
CREATE TABLE IF NOT EXISTS model_runs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, trained_at TEXT NOT NULL,
 n_records INTEGER NOT NULL, n_clusters INTEGER NOT NULL,
 silhouette REAL, davies_bouldin REAL, model_path TEXT NOT NULL,
 status TEXT NOT NULL
);
'''

def connect(db_path=DB):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(DDL)
    return conn
