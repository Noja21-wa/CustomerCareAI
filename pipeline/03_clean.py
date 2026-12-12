"""Étape 3 : nettoyage des réclamations. Usage : python pipeline/03_clean.py"""
import re
import pandas as pd

df = pd.read_csv("data/complaints_sample.csv")
print("Avant nettoyage :", len(df), "lignes")

# 1. Unifier les deux libellés du même produit
df["Product"] = df["Product"].replace(
    "Credit reporting, credit repair services, or other personal consumer reports",
    "Credit reporting or other personal consumer reports",
)

# 2. Nettoyer le texte
def nettoyer(texte):
    texte = re.sub(r"XX/XX/(?:XXXX|\d{2,4})", "[DATE]", texte)
    texte = re.sub(r"(?<![A-Za-z])X{2,}(?![A-Za-z])", "[MASKED]", texte)
    texte = re.sub(r"(\[MASKED\]\s*){2,}", "[MASKED] ", texte)
    texte = re.sub(r"\s+", " ", texte)
    return texte.strip()

df["text_clean"] = df["Consumer complaint narrative"].apply(nettoyer)

# 3. Supprimer les doublons et les textes trop courts
df = df.drop_duplicates(subset="Complaint ID")
df = df.drop_duplicates(subset="text_clean")
df = df[df["text_clean"].str.len() >= 150]
df["text_length"] = df["text_clean"].str.len()

print("Après nettoyage :", len(df), "lignes")
print("\nProduits :")
print(df["Product"].value_counts().head(6))

print("\n=== AVANT ===")
print(df.iloc[0]["Consumer complaint narrative"][:400])
print("\n=== APRES ===")
print(df.iloc[0]["text_clean"][:400])

df.to_csv("data/complaints_clean.csv", index=False)
print("\nFichier créé : data/complaints_clean.csv")
