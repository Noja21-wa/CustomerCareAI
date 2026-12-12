"""Étape 1 : extraire un échantillon de 10 000 réclamations du dataset CFPB (Hugging Face).
Usage (depuis la racine du projet) : python pipeline/01_extract_sample.py
Durée : plusieurs minutes (lecture d'un bloc du fichier Parquet)."""
import os
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

os.makedirs("data", exist_ok=True)

fs = HfFileSystem()
chemin = "datasets/buildpaths/complaint_Data_Finance/complaints_Finance_full.parquet"

colonnes = [
    "Date received", "Product", "Sub-product", "Issue", "Sub-issue",
    "Consumer complaint narrative", "Company", "State",
    "Company response to consumer", "Timely response?", "Complaint ID",
]

print("Lecture du bloc 8... (cela peut prendre plusieurs minutes, ne ferme pas le terminal)")
with fs.open(chemin, "rb") as f:
    pf = pq.ParquetFile(f)
    df = pf.read_row_group(8, columns=colonnes).to_pandas()

print("Lignes lues :", len(df))
print("Période :", df["Date received"].min(), "->", df["Date received"].max())

df = df[df["Consumer complaint narrative"].notna()]
df = df[df["Consumer complaint narrative"].str.len() >= 200]
print("Lignes avec un texte exploitable :", len(df))

echantillon = df.sample(n=min(10000, len(df)), random_state=42)
echantillon.to_csv("data/complaints_sample.csv", index=False)

print("\nFichier créé : data/complaints_sample.csv")
print(echantillon["Product"].value_counts().head(10))
