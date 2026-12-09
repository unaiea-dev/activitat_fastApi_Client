import os
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import requests

BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PNG = Path(__file__).resolve().parent / "analisi_spotify.png"


def verificar_servidor() -> dict:
    """Comprova que el servidor FastAPI està actiu."""
    resp = requests.get(f"{BASE_URL}/", timeout=5)
    resp.raise_for_status()
    info = resp.json()
    print(f"[API] {info['missatge']} (Registres inicials: {info['total_cancons']})")
    return info


def descarregar_dataset_paginat(limit: int = 100) -> list[dict]:
    """Descarrega totes les cançons fent peticions paginades successives."""
    totes: list[dict] = []
    skip = 0

    while True:
        resp = requests.get(
            f"{BASE_URL}/elements",
            params={"skip": skip, "limit": limit},
            timeout=10,
        )
        resp.raise_for_status()
        dades = resp.json()

        lots = dades.get("resultats", [])
        total = dades.get("total_coincidencies", 0)
        if not lots:
            break

        totes.extend(lots)
        skip += limit
        print(f"[Paginació] Descarregades {len(totes)} / {total} cançons...")

        if len(totes) >= total:
            break

    return totes


def analitzar_amb_pandas(registres: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Converteix a DataFrame, neteja nuls i calcula agregacions per gènere."""
    df = pd.DataFrame(registres)
    df = df.dropna(subset=["track_id", "track_name", "artists", "track_genre", "popularity", "duration_ms", "loudness"]).copy()
    df["duration_min"] = df["duration_ms"] / 60000.0

    agrupacio = (
        df.groupby("track_genre")
        .agg(
            total_cancons=("track_id", "count"),
            popularitat_mitjana=("popularity", "mean"),
            durada_mitjana_min=("duration_min", "mean"),
            volum_mitja_db=("loudness", "mean"),
        )
        .round(2)
        .sort_values(by=["total_cancons", "popularitat_mitjana"], ascending=[False, False])
    )

    print("\n--- Resum d'Estadístiques (Top 10 gèneres) ---")
    print(agrupacio.head(10).to_string())
    return df, agrupacio


def generar_grafics(df: pd.DataFrame, agrupacio: pd.DataFrame, output_path: Path) -> None:
    """Genera un panell amb dos gràfics ben etiquetats i el desa en PNG."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    fig.suptitle("Anàlisi Visual del Dataset de Spotify", fontsize=15, fontweight="bold")

    # Gràfic 1: Popularitat mitjana dels 10 gèneres amb més cançons
    top10 = agrupacio.head(10).sort_values(by="popularitat_mitjana", ascending=True)
    bars = ax1.barh(
        top10.index,
        top10["popularitat_mitjana"],
        color="#1DB954",
        edgecolor="#191414",
        label="Popularitat mitjana (0-100)",
    )
    ax1.set_title("Popularitat Mitjana dels Top 10 Gèneres (per volum)")
    ax1.set_xlabel("Popularitat Mitjana")
    ax1.set_ylabel("Gènere Musical")
    ax1.set_xlim(0, 100)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.legend(loc="lower right")
    for bar in bars:
        width = bar.get_width()
        ax1.text(width + 1.5, bar.get_y() + bar.get_height() / 2, f"{width:.1f}", va="center", fontsize=9)

    # Gràfic 2: Histograma de distribució de la popularitat
    mitjana_pop = df["popularity"].mean()
    mediana_pop = df["popularity"].median()
    ax2.hist(df["popularity"], bins=20, color="#4C72B0", edgecolor="white", alpha=0.85, label="Cançons")
    ax2.axvline(mitjana_pop, color="#E63946", linestyle="--", linewidth=2, label=f"Mitjana: {mitjana_pop:.1f}")
    ax2.axvline(mediana_pop, color="#F4A261", linestyle=":", linewidth=2, label=f"Mediana: {mediana_pop:.1f}")
    ax2.set_title("Distribució de la Popularitat de les Cançons")
    ax2.set_xlabel("Popularitat (0-100)")
    ax2.set_ylabel("Nombre de Cançons")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close(fig)
    print(f"\n[Gràfics] Panell desat correctament a: {output_path}")


def provar_crud() -> None:
    """Executa proves de creació (POST), validació (422), lectura (GET) i eliminació (DELETE)."""
    print("\n--- Proves CRUD (POST / Validació / DELETE) ---")
    test_id = "test_track_crud_001"
    nova_canco = {
        "track_id": test_id,
        "artists": "Artista de Prova",
        "track_name": "Cançó de Prova CRUD",
        "popularity": 75,
        "duration_ms": 195000,
        "loudness": -6.5,
        "track_genre": "indie",
    }

    # Neteja prèvia per si havia quedat d'una execució anterior
    requests.delete(f"{BASE_URL}/elements/{test_id}", timeout=5)

    # 1. POST vàlid -> 201 Created
    r_post = requests.post(f"{BASE_URL}/elements", json=nova_canco, timeout=5)
    assert r_post.status_code == 201, f"Esperat 201, rebut {r_post.status_code}: {r_post.text}"
    print(f"[POST /elements] Creada cançó '{test_id}' -> HTTP {r_post.status_code}")

    # 2. POST invàlid (popularity > 100) -> 422 Unprocessable Entity
    canco_invalida = {**nova_canco, "track_id": "test_invalid", "popularity": 150}
    r_invalid = requests.post(f"{BASE_URL}/elements", json=canco_invalida, timeout=5)
    assert r_invalid.status_code == 422, f"Esperat 422, rebut {r_invalid.status_code}"
    print(f"[POST /elements invàlid] Validació Pydantic correcta -> HTTP {r_invalid.status_code}")

    # 3. GET detall -> 200 OK
    r_get = requests.get(f"{BASE_URL}/elements/{test_id}", timeout=5)
    assert r_get.status_code == 200, f"Esperat 200, rebut {r_get.status_code}"
    print(f"[GET /elements/{test_id}] Verificada existència -> HTTP {r_get.status_code}")

    # 4. DELETE -> 200 OK
    r_del = requests.delete(f"{BASE_URL}/elements/{test_id}", timeout=5)
    assert r_del.status_code == 200, f"Esperat 200, rebut {r_del.status_code}"
    print(f"[DELETE /elements/{test_id}] Eliminada correctament -> HTTP {r_del.status_code}")

    # 5. GET posterior a l'eliminació -> 404 Not Found
    r_not_found = requests.get(f"{BASE_URL}/elements/{test_id}", timeout=5)
    assert r_not_found.status_code == 404, f"Esperat 404, rebut {r_not_found.status_code}"
    print(f"[GET /elements/{test_id}] Comprovació post-eliminació -> HTTP {r_not_found.status_code}")


def main() -> int:
    try:
        verificar_servidor()
        registres = descarregar_dataset_paginat(limit=100)
        df, agrupacio = analitzar_amb_pandas(registres)
        generar_grafics(df, agrupacio, OUTPUT_PNG)

        r_stats = requests.get(f"{BASE_URL}/estadistiques", timeout=5)
        r_stats.raise_for_status()
        print(f"\n[GET /estadistiques] Resposta rebuda ({len(r_stats.json())} camps principals).")

        provar_crud()
        print("\nTotes les proves i l'anàlisi visual s'han completat amb èxit!")
        return 0
    except requests.exceptions.ConnectionError:
        print(f"Error: No s'ha pogut connectar amb {BASE_URL}. Assegura't d'executar primer 'python main.py'.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Error inesperat: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
