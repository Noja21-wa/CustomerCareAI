"""Évaluation RAGAS de CustomerCare AI (ragas 0.4.x).

Mesure 4 métriques RAGAS sur les réclamations de evaluation/evaluate.py :
  - faithfulness       : la note de l'agent est-elle soutenue par les dossiers retrouvés ?
  - answer_relevancy   : la note répond-elle à la réclamation ?
  - context_precision  : les dossiers utiles sont-ils classés en premier ?   (avec référence)
  - context_recall     : les dossiers retrouvés contiennent-ils ce qu'il faut ? (avec référence)

Usage, depuis la racine du projet, dans l'environnement RAGAS :
    python evaluation/ragas_eval.py

Variables facultatives :
    RAGAS_N       nombre de réclamations à évaluer (défaut : toutes, choisies en alternant les langues)
    JUDGE_MODEL   modèle juge (défaut : gemini-3.5-flash-lite)

Le script reprend automatiquement après une interruption (quota atteint) grâce à
evaluation/ragas_progress.json. Résultats : evaluation/ragas_resultats.md
"""
import asyncio
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")  # pas de statistiques d'usage envoyées à RAGAS

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from openai import AsyncOpenAI
from ragas.embeddings.base import embedding_factory
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecisionWithReference,
    ContextRecall,
    Faithfulness,
)

from rag import GEN_MODEL, build_prompt, confidence, retrieve
from rag import client as gen_client

PROGRESS = HERE / "ragas_progress.json"
REPORT = HERE / "ragas_resultats.md"

BASE_URL = os.environ.get("RAGAS_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "gemini-3.5-flash-lite")
EMBED_MODEL = "gemini-embedding-001"
METRICS = ["faithfulness", "answer_relevancy", "context_precision_with_reference", "context_recall"]


class QuotaExhausted(Exception):
    pass


def is_daily_quota(error):
    text = str(error).lower()
    return "perday" in text or "per day" in text or "daily" in text


# ---------- préparation des échantillons ----------
def load_questions():
    """Les réclamations de evaluate.py : (langue, texte, produits attendus, comparer)."""
    spec = importlib.util.spec_from_file_location("evaluate_questions", HERE / "evaluate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.IN_SCOPE


def select(items, n):
    """Choisit n réclamations en alternant les langues (EN, FR, Darija, EN, ...)."""
    groups = {}
    for i, item in enumerate(items):
        groups.setdefault(item[0], []).append(i)
    order = []
    while any(groups.values()):
        for langue in groups:
            if groups[langue]:
                order.append(groups[langue].pop(0))
    return order[:n]


def context_strings(cas):
    """Les dossiers tels que Gemini les a reçus dans le prompt (même format que rag.build_prompt)."""
    out = []
    for c in cas:
        m = c["meta"]
        out.append(
            f"[CASE {m['complaint_id']}] Product: {m['product']} | Issue: {m['issue']} | "
            f"Company response: {m['response']}\nComplaint text: {c['text'][:1200]}"
        )
    return out


MARKERS = re.compile(r"\s*\((?:supported by[^)]*|general suggestion[^)]*)\)", re.I)


def agent_note(report):
    """La note pour l'agent : résumé et pistes de traitement (sans le brouillon de réponse au client)."""
    parts = re.split(r"\*{0,2}\s*(\d)\.\s+[^\n*]*\*{0,2}\n", report)[1:]
    sections = {parts[i]: parts[i + 1].strip() for i in range(0, len(parts) - 1, 2)}
    text = (sections.get("1", "") + "\n" + sections.get("3", "")).strip() or report
    text = MARKERS.sub("", text)
    return re.sub(r"^\s*[*\-•]\s+", "- ", text, flags=re.M)


def reference_for(attendus):
    """Référence minimale : le thème attendu. Ce n'est pas une réponse d'expert."""
    return f"Similar historical complaints about {attendus[0]}, with how each of them was closed."


def retry(fn, label):
    for essai in range(4):
        try:
            return fn()
        except Exception as e:
            if is_daily_quota(e):
                raise QuotaExhausted(str(e))
            print(f"  ({label}) erreur, nouvel essai dans {30 * (essai + 1)}s : {str(e)[:100]}")
            time.sleep(30 * (essai + 1))
    raise QuotaExhausted(f"Échecs répétés sur {label}")


def load():
    if not PROGRESS.exists():
        return {}
    with open(PROGRESS, encoding="utf-8") as f:
        return json.load(f)


def save(data):
    with open(PROGRESS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


# ---------- juge RAGAS (Gemini via son point d'accès compatible OpenAI) ----------
def build_judge():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY introuvable : vérifie le fichier .env à la racine du projet.")
    client = AsyncOpenAI(api_key=key, base_url=BASE_URL, max_retries=5)
    llm = llm_factory(JUDGE_MODEL, client=client, max_tokens=4096, reasoning_effort="low")
    embeddings = embedding_factory("openai", model=EMBED_MODEL, client=client)
    return llm, embeddings


async def score_missing(entry, llm, embeddings):
    """Calcule seulement les métriques qui manquent encore pour cet échantillon."""
    ctx, q, resp, ref = entry["contexts"], entry["question"], entry["response"], entry["reference"]
    jobs = {
        "faithfulness": (Faithfulness(llm=llm), dict(user_input=q, response=resp, retrieved_contexts=ctx)),
        "answer_relevancy": (AnswerRelevancy(llm=llm, embeddings=embeddings), dict(user_input=q, response=resp)),
        "context_precision_with_reference": (ContextPrecisionWithReference(llm=llm), dict(user_input=q, reference=ref, retrieved_contexts=ctx)),
        "context_recall": (ContextRecall(llm=llm), dict(user_input=q, reference=ref, retrieved_contexts=ctx)),
    }
    for name, (metric, kwargs) in jobs.items():
        if entry["scores"].get(name) is not None:
            continue
        for essai in range(3):
            try:
                entry["scores"][name] = float((await metric.ascore(**kwargs)).value)
                entry["errors"].pop(name, None)
                break
            except Exception as e:
                if is_daily_quota(e):
                    raise QuotaExhausted(str(e))
                entry["errors"][name] = str(e)[:200]
                await asyncio.sleep(20 * (essai + 1))


async def run():
    questions = load_questions()
    n = int(os.environ.get("RAGAS_N", len(questions)))
    chosen = select(questions, n)
    data = load()
    llm, embeddings = build_judge()
    if JUDGE_MODEL == GEN_MODEL:
        print(f"Note : le juge ({JUDGE_MODEL}) est aussi le modèle qui génère les réponses. "
              "Pour un jugement plus indépendant : set JUDGE_MODEL=gemini-3.5-flash (quota plus faible).")

    for rang, i in enumerate(chosen, 1):
        langue, q, attendus, _ = questions[i]
        key = f"q{i}"
        print(f"[{rang}/{len(chosen)}] {langue} : {q[:60]}")
        entry = data.get(key)
        if entry is None:
            cas = retry(lambda: retrieve(q), "embedding")
            niveau = confidence(cas)
            entry = {"langue": langue, "question": q, "niveau": niveau, "best": cas[0]["similarite"],
                     "contexts": context_strings(cas), "reference": reference_for(attendus),
                     "response": "", "scores": {}, "errors": {}}
            if niveau != "none":
                prompt = build_prompt(q, cas, niveau)
                report = retry(lambda: gen_client.models.generate_content(model=GEN_MODEL, contents=prompt).text, GEN_MODEL)
                entry["response"] = agent_note(report)
            data[key] = entry
            save(data)
        if entry["niveau"] == "none":
            print("  garde-fou : aucun cas fiable, échantillon ignoré")
            continue
        try:
            await score_missing(entry, llm, embeddings)
        except QuotaExhausted as e:
            save(data)
            raise SystemExit(f"Quota atteint : relance plus tard, la progression est sauvegardée. ({str(e)[:100]})")
        save(data)
        short = dict(zip(METRICS, ["faithfulness", "relevancy", "precision", "recall"]))
        print("  " + " | ".join(f"{short[k]}={fmt(entry['scores'].get(k))}" for k in METRICS))
        await asyncio.sleep(2)

    write_report(data, chosen)


# ---------- rapport ----------
def mean(values):
    values = [v for v in values if v is not None]
    return (sum(values) / len(values), len(values)) if values else (None, 0)


def fmt(x):
    return "n/a" if x is None else f"{x:.2f}"


def write_report(data, chosen):
    entries = [data[f"q{i}"] for i in chosen if f"q{i}" in data]
    scored = [e for e in entries if e["niveau"] != "none"]
    lines = ["# Résultats RAGAS\n",
             f"- Réclamations évaluées : **{len(scored)}** sur {len(entries)} (garde-fou « aucun cas » : {len(entries) - len(scored)})",
             f"- Modèle juge : `{JUDGE_MODEL}` · embeddings : `{EMBED_MODEL}` · ragas 0.4.x\n",
             "## Moyennes par métrique\n",
             "| Métrique | Moyenne | Échantillons notés |", "|---|---|---|"]
    labels = {"faithfulness": "Faithfulness (fidélité aux dossiers)", "answer_relevancy": "Answer relevancy (pertinence de la note)",
              "context_precision_with_reference": "Context precision (classement des dossiers)", "context_recall": "Context recall (couverture des dossiers)"}
    for m in METRICS:
        avg, count = mean([e["scores"].get(m) for e in scored])
        lines.append(f"| {labels[m]} | {fmt(avg)} | {count} |")
    lines += ["\n## Par langue\n", "| Langue | Faithfulness | Answer relevancy | Context precision | Context recall |", "|---|---|---|---|---|"]
    for langue in dict.fromkeys(e["langue"] for e in scored):
        sub = [e for e in scored if e["langue"] == langue]
        cells = [fmt(mean([e["scores"].get(m) for e in sub])[0]) for m in METRICS]
        lines.append(f"| {langue} ({len(sub)}) | " + " | ".join(cells) + " |")
    lines += ["\n## Détail par réclamation\n", "| # | Langue | Confiance | Faithfulness | Relevancy | Precision | Recall |", "|---|---|---|---|---|---|---|"]
    for k, e in enumerate(scored, 1):
        lines.append(f"| {k} | {e['langue']} | {e['niveau']} | " + " | ".join(fmt(e["scores"].get(m)) for m in METRICS) + " |")
    failed = [(e["question"][:40], m, e["errors"][m]) for e in scored for m in METRICS if e["scores"].get(m) is None and m in e["errors"]]
    if failed:
        lines.append("\n## Métriques non calculées\n")
        lines += [f"- « {q}… » · {m} : {err[:120]}" for q, m, err in failed]
    lines += ["\n## Comment lire ces résultats\n",
              "- **Faithfulness** : part des affirmations de la note soutenues par les dossiers. Elle est volontairement < 1 quand l'assistant "
              "ajoute une « suggestion générale » (signalée « hors dossiers » dans l'interface).",
              "- **Answer relevancy** : mesure par embeddings si la note répond à la réclamation ; elle dépasse rarement 0,9 même pour une bonne réponse.",
              "- **Context precision / recall** : calculées avec une *référence minimale* (le thème attendu), écrite par nous, pas par un expert. "
              "Elles mesurent surtout si les dossiers retrouvés sont du bon thème.",
              "- Le juge est un modèle Gemini : ses verdicts varient d'une exécution à l'autre, et avec peu d'échantillons une seule erreur déplace nettement la moyenne."]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:16]))
    print(f"\nRapport complet : {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(run())