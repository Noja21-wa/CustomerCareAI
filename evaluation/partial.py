"""Résumé des résultats partiels de l'évaluation (aucun appel à Gemini)."""
import json
from pathlib import Path

d = json.load(open(Path(__file__).parent / "eval_progress.json", encoding="utf-8"))
for k, r in d.items():
    if k.startswith("in"):
        print(f"{k:4} | {r['langue']:6} | score {r['best']} | {r['niveau']:4} | "
              f"bon produit en 1er: {r['top1']} | précision@4: {r['prec4']:.2f} | "
              f"pistes soutenues: {r['supported']}/{r['claims']} | citations valides: {r['cites_valid']}")
