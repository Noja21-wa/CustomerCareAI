"""Expérience 1 : une même réclamation en 4 langues (anglais, français, darija arabe et arabizi).
Usage (depuis la racine) : python -m evaluation.exp_langues_1"""
from rag import retrieve

tests = {
    "Anglais": "I found an incorrect late payment on my credit report and the credit bureau refuses to remove it.",
    "Français": "J'ai trouvé un retard de paiement erroné sur mon rapport de crédit et le bureau refuse de le supprimer.",
    "Darija (arabe)": "لقيت شي تأخير ف الخلاص ماشي صحيح ف تقرير الكريدي ديالي، والمكتب مابغاش يمسحو.",
    "Darija (arabizi)": "L9it ta2khir f lkhlas machi s7i7 f taqrir credit dyali, w lbureau mabghach ymss7o.",
}

for langue, question in tests.items():
    print(f"\n=== {langue} ===")
    for c in retrieve(question, n_results=3):
        print(f"  {c['similarite']} | {c['meta']['issue']}")
