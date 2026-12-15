from functools import lru_cache
from pathlib import Path
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .config import MODELS
from .features import FEATURES

app = FastAPI(title='BI Comercios Ecuador', version='1.0.0')

class Commerce(BaseModel):
    category: str = Field(examples=['restaurant'])
    city: str = Field(examples=['Cuenca'])
    has_name: int = Field(ge=0, le=1, default=1)
    has_opening_hours: int = Field(ge=0, le=1, default=0)
    has_website: int = Field(ge=0, le=1, default=0)
    has_phone: int = Field(ge=0, le=1, default=0)
    has_address: int = Field(ge=0, le=1, default=0)
    tags_count: int = Field(ge=0, le=1000, default=4)

@lru_cache(maxsize=1)
def load_model():
    path = MODELS / 'kmeans_comercios.joblib'
    if not path.exists():
        raise FileNotFoundError('Modelo no entrenado. Ejecute python -m src.train')
    return joblib.load(path)  # SOLO cargue archivos joblib locales generados por este proyecto.

@app.get('/health')
def health():
    path = MODELS / 'kmeans_comercios.joblib'
    return {'status': 'ok' if path.exists() else 'missing_model', 'model_ready': path.exists()}

@app.post('/cluster')
def cluster(commerce: Commerce):
    try:
        artifact = load_model()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    frame = pd.DataFrame([commerce.model_dump()])[FEATURES]
    label = int(artifact['pipeline'].predict(frame)[0])
    profile = next((p for p in artifact.get('profiles', []) if int(p['cluster']) == label), None)
    return {'cluster': label, 'model_trained_at': artifact['trained_at'], 'profile': profile,
            'meaning': 'Grupo de similitud. El perfil muestra el promedio de los comercios del grupo.'}
