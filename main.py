import pandas as pd
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Query

# Carregar el dataset de Spotify
DATASET_PATH = Path(__file__).resolve().parent / "datos.csv"
df_spotify = pd.read_csv(DATASET_PATH)

print(f"Dataset carregat correctament amb {len(df_spotify)} cançons i {len(df_spotify.columns)} columnes.")

# Crear la instància de l'API
app = FastAPI(
    title="API RESTful del Spotify",
    description="API interactiva per consultar estadístiques sobre la música",
    version="1.0.0"
)

@app.get("/", tags=["General"])
def inici():
    """Endpoint d'acollida amb informació general de l'API."""
    return {
        "missatge": "Benvingut/da a l'API del Spotify!",
        "total_cancons": len(df_spotify),
        "documentacio_interactiva": "/docs"
    }

class CancoCreate(BaseModel):
    track_id: str = Field(..., min_length=1, description="Identificador de la cançó a Spotify")
    artists: str = Field(..., min_length=1, description="Artista o artistes de la cançó")
    track_name: str = Field(..., min_length=1, description="Nom de la cançó")
    popularity: int = Field(..., ge=0, le=100, description="Popularitat (0 a 100)")
    duration_ms: int = Field(..., gt=0, description="Durada en mil·lisegons")
    loudness: float = Field(..., le=10, description="Volum mitjà en decibels")
    track_genre: str = Field(..., min_length=1, description="Gènere musical")

# Rutes /elements segons l'especificació de la pràctica (en aquest dataset representen cançons de Spotify).
@app.get("/elements", tags=["Elements"])
def llistar_cancons(
    skip: int = Query(0, ge=0, description="Nombre de registres a saltar"),
    limit: int = Query(10, ge=1, le=100, description="Nombre màxim de registres a retornar"),
    min_popularity: Optional[int] = Query(None, ge=0, le=100, description="Filtrar per popularitat mínima (0 a 100)"),
    track_genre: Optional[str] = Query(None, description="Filtrar per gènere musical"),
    artist: Optional[str] = Query(None, description="Filtrar per artista"),
    search: Optional[str] = Query(None, description="Cerca textual pel nom de la cançó")
):
    filtered = df_spotify.copy()

    if min_popularity is not None:
        filtered = filtered[filtered['popularity'] >= min_popularity]
    if track_genre:
        filtered = filtered[filtered['track_genre'].astype(str).str.lower() == track_genre.lower()]
    if artist:
        filtered = filtered[filtered['artists'].astype(str).str.contains(artist, case=False, na=False)]
    if search:
        filtered = filtered[filtered['track_name'].astype(str).str.contains(search, case=False, na=False)]

    total_coincidencies = len(filtered)
    resultats = filtered.iloc[skip : skip + limit].to_dict(orient="records")

    return {
        "total_coincidencies": total_coincidencies,
        "skip": skip,
        "limit": limit,
        "resultats": resultats
    }

@app.get("/elements/{track_id}", tags=["Elements"])
def detall_song(track_id: str):
    resultat = df_spotify[df_spotify['track_id'] == track_id]

    if resultat.empty:
        resultat = df_spotify[df_spotify['track_name'] == track_id]

    if resultat.empty:
        raise HTTPException(
            status_code=404,
            detail=f"La cançó amb ID/nom {track_id} no s'ha trobat a la base de dades."
        )

    canco = resultat.iloc[0].to_dict()
    return {"canco_id": canco["track_id"], "dades": canco}

@app.get("/estadistiques", tags=["Analítica"])
def obtenir_estadistiques():
    total = len(df_spotify)
    if total == 0:
        return {
            "total_cancons": 0,
            "total_generes": 0,
            "total_artistes_unics": 0,
            "popularitat": {"mitjana": 0, "minima": 0, "maxima": 0},
            "durada_mitjana_ms": 0,
            "durada_mitjana_min": 0,
            "volum_mitja_db": 0,
            "canco_mes_popular": None,
            "top_generes": {}
        }

    pop_series = df_spotify['popularity'].dropna()
    dur_series = df_spotify['duration_ms'].dropna()
    loud_series = df_spotify['loudness'].dropna()

    # Cançó més popular
    idx_max = pop_series.idxmax()
    top_row = df_spotify.loc[idx_max]
    canco_mes_popular = {
        "track_id": str(top_row['track_id']),
        "track_name": str(top_row['track_name']),
        "artists": str(top_row['artists']),
        "popularity": int(top_row['popularity']),
        "track_genre": str(top_row['track_genre'])
    }

    # Desglossament dels 10 gèneres amb més cançons
    top_generes = {}
    grouped = (
        df_spotify.groupby('track_genre', dropna=True)
        .agg(
            total_cancons=('track_id', 'count'),
            popularitat_mitjana=('popularity', 'mean'),
            durada_mitjana_ms=('duration_ms', 'mean'),
            volum_mitja_db=('loudness', 'mean')
        )
        .sort_values(by=['total_cancons', 'popularitat_mitjana'], ascending=[False, False])
        .head(10)
    )

    for genere, row in grouped.iterrows():
        top_generes[str(genere)] = {
            "total_cancons": int(row['total_cancons']),
            "popularitat_mitjana": round(float(row['popularitat_mitjana']), 2),
            "durada_mitjana_min": round(float(row['durada_mitjana_ms']) / 60000, 2),
            "volum_mitja_db": round(float(row['volum_mitja_db']), 2)
        }

    dur_mean = float(dur_series.mean()) if not dur_series.empty else 0.0

    return {
        "total_cancons": total,
        "total_generes": int(df_spotify['track_genre'].nunique(dropna=True)),
        "total_artistes_unics": int(df_spotify['artists'].nunique(dropna=True)),
        "popularitat": {
            "mitjana": round(float(pop_series.mean()), 2) if not pop_series.empty else 0,
            "minima": int(pop_series.min()) if not pop_series.empty else 0,
            "maxima": int(pop_series.max()) if not pop_series.empty else 0
        },
        "durada_mitjana_ms": round(dur_mean, 2),
        "durada_mitjana_min": round(dur_mean / 60000, 2),
        "volum_mitja_db": round(float(loud_series.mean()), 2) if not loud_series.empty else 0,
        "canco_mes_popular": canco_mes_popular,
        "top_generes": top_generes
    }

@app.post("/elements", status_code=201, tags=["Elements"])
def crear_canco(canco: CancoCreate):
    global df_spotify
    if not df_spotify[df_spotify['track_id'] == canco.track_id].empty:
        raise HTTPException(
            status_code=409,
            detail=f"Ja existeix una cançó amb track_id {canco.track_id}."
        )
    nou_dict = canco.model_dump()
    df_spotify = pd.concat([df_spotify, pd.DataFrame([nou_dict])], ignore_index=True)
    return {
        "missatge": "Cançó afegida amb èxit",
        "canco_id": canco.track_id,
        "dades": nou_dict
    }

@app.delete("/elements/{track_id}", tags=["Elements"])
def eliminar_canco(track_id: str):
    global df_spotify
    mask = df_spotify['track_id'] == track_id
    if not mask.any():
        raise HTTPException(
            status_code=404,
            detail=f"La cançó amb ID {track_id} no s'ha trobat."
        )

    df_spotify = df_spotify[~mask].reset_index(drop=True)
    return {"missatge": f"Cançó amb ID {track_id} eliminada correctament."}


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(app, host="127.0.0.1", port=8000)
