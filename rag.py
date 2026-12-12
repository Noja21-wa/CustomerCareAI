import os
import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
db = chromadb.PersistentClient(path="chroma_db").get_collection("complaints")

GEN_MODEL = "gemini-3.5-flash-lite"
EMBED_MODEL = "gemini-embedding-001"

SEUIL_AUCUN = 0.62   # en dessous : aucun cas fiable
SEUIL_BON = 0.70     # au-dessus : bon rapprochement


def retrieve(question, n_results=4):
    """Étape Retrieval : trouver les cas les plus proches."""
    res = client.models.embed_content(
        model=EMBED_MODEL,
        contents=[question],
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )
    r = db.query(query_embeddings=[res.embeddings[0].values], n_results=n_results)
    cas = []
    for doc, meta, dist in zip(r["documents"][0], r["metadatas"][0], r["distances"][0]):
        cas.append({"text": doc, "meta": meta, "similarite": round(1 - dist, 3)})
    return cas


def confidence(cas):
    """Niveau de confiance selon le meilleur score : none, weak ou good."""
    if not cas:
        return "none"
    top = max(c["similarite"] for c in cas)
    if top < SEUIL_AUCUN:
        return "none"
    return "weak" if top < SEUIL_BON else "good"


def build_prompt(question, cas, niveau):
    """Étape Augmentation : construire le prompt."""
    contexte = ""
    for c in cas:
        m = c["meta"]
        contexte += (
            f"\n[CASE {m['complaint_id']}] Product: {m['product']} | "
            f"Issue: {m['issue']} | Company response: {m['response']}\n"
            f"Complaint text: {c['text'][:1200]}\n"
        )
    avertissement = ""
    if niveau == "weak":
        avertissement = (
            "WARNING: the historical cases are only weakly similar to the new complaint. "
            "Start section 1 by saying that the cases found may not be relevant. "
            "Do not present any step as supported by a case unless the case is clearly about the same problem.\n"
        )
    return f"""You assist a customer-complaint agent. Use ONLY the historical cases below.
Never invent procedures, laws, amounts or promises. If the cases are not enough, say so.
{avertissement}
NEW COMPLAINT (may be in English, French or Moroccan Darija, in Arabic or Latin letters):
{question}

HISTORICAL CASES (in English):
{contexte}

Write exactly these 4 sections, with these exact headers on their own line:
**1. Résumé**
**2. Dossiers similaires**
**3. Pistes de traitement**
**4. Réponse au client**

Language rules:
- Sections 1, 2 and 3 are in FRENCH, whatever the language of the complaint.
- Section 4 (draft reply to the customer): write it in the language of the complaint. If the complaint is English, write English. If it is French, write French. If it is Darija or Arabic, write it in simple, polite FRENCH.
- Section 4 must be short, polite, and must not promise a refund or a deadline.

Content rules:
- Section 1: two sentences.
- Section 2: for each useful case, one bullet "[CASE id] - how it was closed".
- Section 3: bullets. After a step supported by a case, add exactly "(supported by Case ID)". After any general suggestion that does not come from the cases, add exactly "(general suggestion, not from the cases)". Keep these two English markers literally.
The agent makes the final decision."""


def rapport_sans_cas():
    """Rapport fixe quand aucun cas n'est assez proche (pas d'appel à Gemini)."""
    return (
        "**1. Résumé**\n"
        "Aucun dossier de l'historique n'est assez proche de cette réclamation pour servir de référence.\n\n"
        "**2. Dossiers similaires**\n"
        "* Aucun dossier fiable.\n\n"
        "**3. Pistes de traitement**\n"
        "* Traiter la réclamation manuellement, sans s'appuyer sur l'historique.\n"
        "* Vérifier si la demande relève bien du périmètre de l'entreprise.\n\n"
        "**4. Réponse au client**\n"
    )


def ask(question):
    cas = retrieve(question)
    niveau = confidence(cas)
    if niveau == "none":
        return cas, rapport_sans_cas()
    prompt = build_prompt(question, cas, niveau)
    rep = client.models.generate_content(model=GEN_MODEL, contents=prompt)
    return cas, rep.text
