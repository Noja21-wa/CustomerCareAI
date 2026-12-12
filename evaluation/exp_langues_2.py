"""Expérience 2 : autres sujets dans plusieurs langues, plus deux questions hors sujet.
Usage (depuis la racine) : python -m evaluation.exp_langues_2"""
from rag import retrieve

tests = {
    "Prêt immobilier (français)": "Mon prêteur n'applique pas correctement mes paiements et menace de saisir ma maison.",
    "Recouvrement (darija, arabe)": "شركة ديال الديون كاتعيط ليا 4 مرات ف النهار حتى من منين قلت ليهم يوقفو.",
    "Frais bancaires (darija, arabizi)": "Lbanka khdat meni frais dyal decouvert 3la operation li ma tdat 3mrha.",
    "Frais bancaires (anglais)": "My bank charged overdraft fees for a transaction that never cleared.",
    "HORS SUJET (anglais)": "The pizza I ordered arrived cold and the delivery was late.",
    "HORS SUJET (français)": "Quelle est la météo à Rabat demain ?",
}

for nom, question in tests.items():
    print(f"\n=== {nom} ===")
    for c in retrieve(question, n_results=3):
        m = c["meta"]
        print(f"  {c['similarite']} | {m['product'][:32]} | {m['issue'][:48]}")
