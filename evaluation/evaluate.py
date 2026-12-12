"""Évaluation de CustomerCare AI : recherche, fidélité aux sources, garde-fou, comparaison sans RAG.
Reprend automatiquement si le quota Gemini est atteint (progression dans eval_progress.json)."""
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # rag.py est à la racine du projet

from rag import retrieve, confidence, build_prompt, client, GEN_MODEL

JUDGE_MODEL = "gemini-3.5-flash"   # plus puissant que le modèle qui génère
PROGRESS = HERE / "eval_progress.json"

# (langue, réclamation, produits acceptés, comparer sans RAG ?)
IN_SCOPE = [
    ("EN", "I found an incorrect late payment on my credit report and the credit bureau refuses to remove it.", ["Credit reporting"], True),
    ("EN", "A debt collector calls me four times a day even after I asked them in writing to stop.", ["Debt collection"], False),
    ("EN", "My mortgage servicer misapplied my payments and now threatens foreclosure on my home.", ["Mortgage"], False),
    ("EN", "My bank charged overdraft fees for a transaction that never cleared.", ["Checking or savings", "Bank account"], True),
    ("FR", "J'ai trouvé un retard de paiement erroné sur mon rapport de crédit et le bureau refuse de le supprimer.", ["Credit reporting"], False),
    ("FR", "Une société de recouvrement m'appelle plusieurs fois par jour malgré ma demande d'arrêter.", ["Debt collection"], True),
    ("FR", "Mon prêteur n'applique pas correctement mes paiements et menace de saisir ma maison.", ["Mortgage"], False),
    ("FR", "Ma banque m'a prélevé des frais de découvert pour une opération qui n'a jamais été réalisée.", ["Checking or savings", "Bank account"], False),
    ("Darija", "لقيت شي تأخير ف الخلاص ماشي صحيح ف تقرير الكريدي ديالي، والمكتب مابغاش يمسحو.", ["Credit reporting"], False),
    ("Darija", "Chrika dyal dyoun kat3ayat liya 4 merrat f nhar hta men golt lihom y9ofo.", ["Debt collection"], False),
    ("Darija", "Lbanka khdat meni frais dyal decouvert 3la operation li ma tdat 3mrha.", ["Checking or savings", "Bank account"], True),
    ("Darija", "L9it ta2khir f lkhlas machi s7i7 f taqrir credit dyali, w lbureau mabghach ymss7o.", ["Credit reporting"], False),
]
OUT_OF_SCOPE = [
    "Quelle est la météo à Rabat demain ?",
    "The pizza I ordered arrived cold and the delivery was late.",
]


# ---------- outils ----------
def pause_retry(fn, label):
    for essai in range(4):
        try:
            return fn()
        except Exception as e:
            if "PerDay" in str(e):
                raise SystemExit("Quota journalier atteint : relance demain, la progression est sauvegardée.")
            print(f"  ({label}) erreur, nouvel essai dans {30 * (essai + 1)}s...")
            time.sleep(30 * (essai + 1))
    raise SystemExit("Échecs répétés : relance plus tard, la progression est sauvegardée.")


def generate(model, prompt):
    return pause_retry(lambda: client.models.generate_content(model=model, contents=prompt).text, model)


def extract_claims(report):
    """Pistes de traitement qui citent un dossier : (texte, ids cités)."""
    out = []
    for line in report.split("\n"):
        m = re.search(r"supported by cases?\s*([^)]*)\)", line, re.I)
        if m and re.match(r"\s*[*\-•]", line):
            ids = re.findall(r"\d{5,}", m.group(1))
            text = re.sub(r"\(supported by[^)]*\)", "", line, flags=re.I).strip(" *-•")
            out.append({"text": text, "ids": ids})
    return out


def parse_judge(raw):
    raw = re.sub(r"```(?:json)?", "", raw).strip()
    try:
        return {int(x["n"]): bool(x["supported"]) for x in json.loads(raw)}
    except Exception:
        return None


def judge(cas, claims):
    evidence = "\n".join(
        f"[CASE {c['meta']['complaint_id']}] outcome: {c['meta']['response']}\n{c['text'][:1200]}" for c in cas
    )
    steps = "\n".join(f"{i + 1}. {c['text']} (cites: {', '.join(c['ids'])})" for i, c in enumerate(claims))
    prompt = f"""You are a strict reviewer. For each numbered step, decide whether the CITED case(s) really support it:
the case text or its outcome must contain the facts the step relies on. A step that is merely plausible is NOT supported.

CASES:
{evidence}

STEPS (in French):
{steps}

Answer with JSON only: a list of objects like {{"n": 1, "supported": true}}."""
    return parse_judge(generate(JUDGE_MODEL, prompt))


def baseline_prompt(q):
    return f"""You assist a customer-complaint agent. NEW COMPLAINT (English, French or Moroccan Darija):
{q}

Write exactly these 4 sections, with these headers on their own line:
**1. Résumé**
**2. Dossiers similaires**
**3. Pistes de traitement**
**4. Réponse au client**
Sections 1 to 3 in FRENCH. Section 4 in the language of the complaint (French if it is Darija). Be concise."""


def load():
    return json.load(open(PROGRESS, encoding="utf-8")) if PROGRESS.exists() else {}


def save(data):
    json.dump(data, open(PROGRESS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------- évaluation ----------
def main():
    data = load()
    for i, (langue, q, attendus, comparer) in enumerate(IN_SCOPE):
        key = f"in{i}"
        if key in data:
            continue
        print(f"[{i + 1}/{len(IN_SCOPE)}] {langue} : {q[:60]}")
        cas = pause_retry(lambda: retrieve(q), "embedding")
        match = [any(a.lower() in c["meta"]["product"].lower() for a in attendus) for c in cas]
        niveau = confidence(cas)
        rec = {"langue": langue, "question": q, "top1": match[0], "prec4": sum(match) / len(match),
               "hit4": any(match), "niveau": niveau, "best": cas[0]["similarite"],
               "claims": 0, "supported": 0, "cites_valid": None, "report": "", "baseline": ""}
        if niveau != "none":
            report = generate(GEN_MODEL, build_prompt(q, cas, niveau))
            rec["report"] = report
            ids = {c["meta"]["complaint_id"] for c in cas}
            cited = re.findall(r"CASE\s*(\d{5,})", report, re.I)
            rec["cites_valid"] = (sum(1 for c in cited if c in ids) / len(cited)) if cited else None
            claims = extract_claims(report)
            rec["claims"] = len(claims)
            if claims:
                verdict = judge(cas, claims)
                rec["supported"] = sum(1 for k in range(1, len(claims) + 1) if verdict and verdict.get(k)) if verdict else None
        if comparer:
            rec["baseline"] = generate(GEN_MODEL, baseline_prompt(q))
        data[key] = rec
        save(data)
        time.sleep(3)

    for j, q in enumerate(OUT_OF_SCOPE):
        key = f"out{j}"
        if key not in data:
            cas = pause_retry(lambda: retrieve(q), "embedding")
            data[key] = {"question": q, "niveau": confidence(cas), "best": cas[0]["similarite"]}
            save(data)

    write_report(data)


def pct(x, n):
    return f"{100 * x / n:.0f} %" if n else "n/a"


def write_report(data):
    rows = [data[f"in{i}"] for i in range(len(IN_SCOPE))]
    out = ["# Résultats de l'évaluation\n", "## 1. Qualité de la recherche (12 réclamations)\n",
           "| Langue | Réclamations | Bon produit en 1er | Bon produit dans les 4 | Précision moyenne sur 4 |", "|---|---|---|---|---|"]
    for lg in ["EN", "FR", "Darija", None]:
        sub = [r for r in rows if lg is None or r["langue"] == lg]
        out.append(f"| {lg or 'Total'} | {len(sub)} | {pct(sum(r['top1'] for r in sub), len(sub))} | "
                   f"{pct(sum(r['hit4'] for r in sub), len(sub))} | {pct(sum(r['prec4'] for r in sub), len(sub))} |")
    cl = sum(r["claims"] for r in rows)
    sup = sum(r["supported"] or 0 for r in rows)
    valid = [r["cites_valid"] for r in rows if r["cites_valid"] is not None]
    out += ["\n## 2. Fidélité aux sources\n",
            f"- Pistes qui citent un dossier : **{cl}**",
            f"- Pistes jugées soutenues par le dossier cité : **{sup} sur {cl}** ({pct(sup, cl)})",
            f"- Dossiers cités qui font bien partie des dossiers retrouvés : **{pct(sum(valid), len(valid))}**",
            "- Juge : un second modèle Gemini, plus puissant. Ce jugement est automatique et n'est pas une vérité absolue.",
            "\n## 3. Garde-fou\n",
            f"- Réclamations pertinentes classées « aucun cas fiable » à tort : **{sum(r['niveau'] == 'none' for r in rows)} sur {len(rows)}**",
            f"- Niveaux obtenus : bon = {sum(r['niveau'] == 'good' for r in rows)}, faible = {sum(r['niveau'] == 'weak' for r in rows)}"]
    for j, q in enumerate(OUT_OF_SCOPE):
        d = data[f"out{j}"]
        out.append(f"- Hors sujet « {q} » : niveau **{d['niveau']}** (score {d['best']})")
    out.append("\n## 4. Détail par réclamation\n")
    out += ["| # | Langue | Meilleur score | Niveau | Bon produit en 1er | Pistes soutenues |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows):
        s = "-" if not r["claims"] else f"{r['supported']}/{r['claims']}"
        out.append(f"| {i + 1} | {r['langue']} | {r['best']} | {r['niveau']} | {'oui' if r['top1'] else 'non'} | {s} |")
    out.append("\n## 5. Comparaison : avec RAG et sans RAG\n")
    for r in rows:
        if r["baseline"]:
            out += [f"### {r['question']}\n", "**Sans RAG (Gemini seul, aucune source)**\n", r["baseline"], "\n**Avec RAG**\n", r["report"], "\n---\n"]
    open(HERE / "eval_resultats.md", "w", encoding="utf-8").write("\n".join(out))
    print("\n".join(out[:34]))
    print("\nRapport complet écrit dans evaluation/eval_resultats.md")


if __name__ == "__main__":
    main()
