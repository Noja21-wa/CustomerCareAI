"""Audit manuel : affiche chaque piste citée et le texte du dossier censé la soutenir.
Usage : python evaluation/audit.py in3      (aucun appel à Gemini)"""
import json
import re
import sys
from pathlib import Path

import chromadb

HERE = Path(__file__).resolve().parent

key = sys.argv[1] if len(sys.argv) > 1 else "in3"
data = json.load(open(HERE / "eval_progress.json", encoding="utf-8"))
db = chromadb.PersistentClient(path=str(HERE.parent / "chroma_db")).get_collection("complaints")

r = data[key]
print("QUESTION :", r["question"])
print(f"Résultat du juge : {r['supported']} piste(s) soutenue(s) sur {r['claims']}\n")
n = 0
for line in r["report"].split("\n"):
    m = re.search(r"supported by cases?\s*([^)]*)\)", line, re.I)
    if m and re.match(r"\s*[*\-•]", line):
        n += 1
        print(f"PISTE {n} :", re.sub(r"\(supported by[^)]*\)", "", line, flags=re.I).strip(" *-•"))
        for cid in re.findall(r"\d{5,}", m.group(1)):
            got = db.get(where={"complaint_id": cid}, include=["documents", "metadatas"])
            for doc, meta in zip(got["documents"], got["metadatas"]):
                print(f"   dossier {cid} | {meta['issue']} | issue : {meta['response']}")
                print("   ", doc[:700].replace("\n", " "))
        print()
