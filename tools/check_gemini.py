"""Vérifie que la clé Gemini fonctionne (génération et embeddings). Usage : python tools/check_gemini.py"""
import os
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
cle = os.getenv("GEMINI_API_KEY")
if not cle:
    raise SystemExit("Clé introuvable : vérifie le fichier .env")

client = genai.Client(api_key=cle)

rep = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Explain what a customer complaint is in one sentence.",
)
print("TEST 1 - Génération :", rep.text.strip())

phrases = [
    "My account was charged twice for the same payment.",
    "I was billed two times for one transaction.",
    "The bank closed my mortgage application without telling me.",
]
res = client.models.embed_content(
    model="gemini-embedding-001",
    contents=phrases,
    config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
)
vecteurs = [np.array(e.values) for e in res.embeddings]
print("\nTEST 2 - Taille d'un vecteur :", len(vecteurs[0]), "nombres")

def similarite(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

print("Similarité phrase 1 vs 2 (même problème) :", round(similarite(vecteurs[0], vecteurs[1]), 3))
print("Similarité phrase 1 vs 3 (problème différent) :", round(similarite(vecteurs[0], vecteurs[2]), 3))
