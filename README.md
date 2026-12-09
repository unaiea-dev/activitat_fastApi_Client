# API RESTful amb FastAPI i Client d'Anàlisi Visual (Spotify)

Pràctica d'implementació d'un servei web CRUD amb **FastAPI** i **Pydantic** sobre un dataset de Spotify (`datos.csv`), juntament amb un client Python autònom (`client.py`) que consumeix l'API amb paginació automàtica, analitza les dades amb **Pandas** i genera visualitzacions amb **Matplotlib**.

## Estructura del projecte

- `main.py`: Servidor web FastAPI amb validació Pydantic i operacions CRUD + analítica.
- `client.py`: Client Python que descarrega el dataset paginat, genera el panell gràfic i valida les operacions CRUD.
- `datos.csv`: Dataset de 500 cançons de Spotify amb 7 columnes (`track_id`, `artists`, `track_name`, `popularity`, `duration_ms`, `loudness`, `track_genre`).
- `analisi_spotify.png`: Panell visual exportat pel client.
- `requirements.txt`: Dependències necessàries per executar el projecte.

## Instal·lació

```bash
pip install -r requirements.txt
```

## Execució

1. **Iniciar el servidor FastAPI** (en una primera terminal):

```bash
python main.py
```

El servidor quedarà actiu a `http://127.0.0.1:8000` i la documentació interactiva Swagger estarà disponible a `http://127.0.0.1:8000/docs`.

2. **Executar el client d'anàlisi i proves** (en una segona terminal):

```bash
python client.py
```

## Endpoints principals

- `GET /`: Missatge de benvinguda, total de registres carregats i enllaç a `/docs`.
- `GET /elements`: Llista paginada (`skip`, `limit`) amb filtres (`min_popularity`, `track_genre`, `artist`, `search`).
- `GET /elements/{track_id}`: Detall d'una cançó per `track_id` o `track_name` (`404` si no existeix).
- `POST /elements`: Creació d'un nou registre validat amb `CancoCreate` (`201 Created`, `422` si falla la validació, `409` si ja existeix).
- `DELETE /elements/{track_id}`: Eliminació d'un registre (`200 OK` o `404 Not Found`).
- `GET /estadistiques`: Resum estadístic general i Top 10 gèneres.
