"""Étape 2 : exploration des données. Usage : python pipeline/02_explore.py"""
import pandas as pd

df = pd.read_csv("data/complaints_sample.csv")

print("=== FORME ===")
print(df.shape)

print("\n=== VALEURS MANQUANTES ===")
print(df.isna().sum())

print("\n=== TOP 5 PRODUITS ===")
print(df["Product"].value_counts().head(5))

print("\n=== TOP 10 PROBLEMES (Issue) ===")
print(df["Issue"].value_counts().head(10))

print("\n=== REPONSE DE L'ENTREPRISE ===")
print(df["Company response to consumer"].value_counts())

print("\n=== LONGUEUR DES TEXTES (en caracteres) ===")
print(df["Consumer complaint narrative"].str.len().describe())

print("\n=== EXEMPLE DE RECLAMATION ===")
ligne = df.iloc[0]
print("Produit :", ligne["Product"])
print("Probleme:", ligne["Issue"])
print("Texte   :", ligne["Consumer complaint narrative"][:600])
