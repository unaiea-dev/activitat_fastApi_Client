import pandas as pd
import numpy


df = pd.read_csv('dataset.csv')

myColumns = ["track_id", "artists", "track_name", "popularity", "duration_ms", "loudness", "track_genre"]

df_copia = df[myColumns].copy()
df_copia.to_csv(
    "datos.csv",
    index=False,          # No guarda el índice numérico (0, 1, 2...)
    sep=",",              # Separador por punto y coma (estándar de Excel en español)
    encoding="utf-8-sig"  # Evita problemas con tildes y la "ñ" al abrirlo en Excel
)
print(df_copia.head(5))