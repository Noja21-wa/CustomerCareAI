"""Étape 5 : découpage en chunks, embeddings Gemini et stockage dans ChromaDB.
Usage : python pipeline/05_index_chroma.py
Reprend là où il s'est arrêté si le quota Gemini est atteint (relancer le lendemain)."""
import os
import time
import pandas as pd
import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

N_COMPLAINTS = 1500
CHUNK_SIZE = 1500
OVERLAP = 200
BATCH = 20

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def decouper(texte):
    if len(texte) <= CHUNK_SIZE:
        return [texte]
    morceaux, debut = [], 0
    while debut < len(texte):
        fin = min(debut + CHUNK_SIZE, len(texte))
        if fin < len(texte):
            coupe = texte.rfind(" ", debut + CHUNK_SIZE // 2, fin)
            if coupe != -1:
                fin = coupe
        morceaux.append(texte[debut:fin].strip())
        if fin >= len(texte):
            break
        debut = fin - OVERLAP
    return morceaux

def embed(textes):
    for essai in range(8):
        try:
            res = client.models.embed_content(
                model="gemini-embedding-001",
                contents=textes,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
            )
            return [e.values for e in res.embeddings]
        except Exception as e:
            if "PerDay" in str(e):
                raise SystemExit("Quota journalier atteint : relance demain.")
            attente = 60
            print(f"  Erreur ({str(e)[:80]}). Nouvel essai dans {attente}s...")
            time.sleep(attente)
    raise SystemExit("Echec repete : arrete et relance plus tard.")

df = pd.read_csv("data/complaints_clean.csv")
df = df.sample(n=N_COMPLAINTS, random_state=42)

chunks = []
for _, r in df.iterrows():
    for i, morceau in enumerate(decouper(r["text_clean"])):
        chunks.append({
            "id": f"{r['Complaint ID']}_{i}",
            "text": morceau,
            "meta": {
                "complaint_id": str(r["Complaint ID"]),
                "product": str(r["Product"]),
                "issue": str(r["Issue"]),
                "company": str(r["Company"]),
                "response": str(r["Company response to consumer"]),
                "date": str(r["Date received"]),
            },
        })
print(f"{len(df)} réclamations -> {len(chunks)} chunks")

db = chromadb.PersistentClient(path="chroma_db").get_or_create_collection(
    name="complaints", metadata={"hnsw:space": "cosine"}
)
deja = set(db.get(include=[])["ids"])
a_faire = [c for c in chunks if c["id"] not in deja]
print(f"Déjà indexés : {len(deja)} | A indexer : {len(a_faire)}")

for debut in range(0, len(a_faire), BATCH):
    lot = a_faire[debut:debut + BATCH]
    vecteurs = embed([c["text"] for c in lot])
    db.add(
        ids=[c["id"] for c in lot],
        documents=[c["text"] for c in lot],
        embeddings=vecteurs,
        metadatas=[c["meta"] for c in lot],
    )
    print(f"  {min(debut + BATCH, len(a_faire))}/{len(a_faire)} indexés")
    time.sleep(15)

print("\nTerminé. Chunks dans la base :", db.count())
