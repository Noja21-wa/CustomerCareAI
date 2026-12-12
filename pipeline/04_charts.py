"""Étape 4 : graphiques d'analyse (dossier figures/). Usage : python pipeline/04_charts.py"""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("figures", exist_ok=True)
df = pd.read_csv("data/complaints_clean.csv")
df["year"] = pd.to_datetime(df["Date received"]).dt.year

def barh(serie, titre, fichier):
    plt.figure(figsize=(10, 5))
    serie.sort_values().plot(kind="barh", color="#2563eb")
    plt.title(titre)
    plt.xlabel("Nombre de réclamations")
    plt.tight_layout()
    plt.savefig(f"figures/{fichier}", dpi=120)
    plt.close()

barh(df["Product"].value_counts().head(8), "Top 8 des produits", "1_produits.png")
barh(df["Issue"].value_counts().head(10), "Top 10 des problèmes", "2_problemes.png")
barh(df["Company response to consumer"].value_counts(), "Réponse de l'entreprise", "3_reponses.png")
barh(df["Company"].value_counts().head(10), "Top 10 des entreprises", "4_entreprises.png")

plt.figure(figsize=(10, 4))
df["year"].value_counts().sort_index().plot(kind="bar", color="#2563eb")
plt.title("Réclamations par année")
plt.tight_layout()
plt.savefig("figures/5_annees.png", dpi=120)
plt.close()

plt.figure(figsize=(10, 4))
df[df["text_length"] < 4000]["text_length"].plot(kind="hist", bins=40, color="#2563eb")
plt.title("Longueur des textes (caractères, < 4000)")
plt.tight_layout()
plt.savefig("figures/6_longueur.png", dpi=120)
plt.close()

print("6 graphiques créés dans le dossier figures/")
