"""Tests de la logique du RAG (garde-fou, prompt, rapport fixe) et du script d'évaluation.
Aucun appel à Gemini : seules des fonctions pures sont testées."""
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def charger(nom, fichier):
    spec = importlib.util.spec_from_file_location(nom, ROOT / fichier)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as e:  # clé absente, base Chroma introuvable...
        pytest.skip(f"{fichier} impossible à charger dans cet environnement : {e}")
    return module


@pytest.fixture(scope="module")
def rag():
    return charger("rag_reel", "rag.py")


def cas(*scores):
    return [{"text": "t", "similarite": s,
             "meta": {"complaint_id": str(100000 + i), "product": "P", "issue": "I", "response": "Closed"}}
            for i, s in enumerate(scores)]


# ---------- garde-fou ----------
@pytest.mark.parametrize("scores, attendu", [
    ([0.55, 0.50], "none"),
    ([0.619], "none"),
    ([0.62], "weak"),
    ([0.679, 0.60], "weak"),
    ([0.699], "weak"),
    ([0.70], "good"),
    ([0.796, 0.50], "good"),
])
def test_niveaux_de_confiance(rag, scores, attendu):
    assert rag.confidence(cas(*scores)) == attendu


def test_aucun_resultat_donne_aucune_confiance(rag):
    assert rag.confidence([]) == "none"


def test_le_niveau_depend_du_meilleur_score_pas_de_l_ordre(rag):
    assert rag.confidence(cas(0.5, 0.8)) == rag.confidence(cas(0.8, 0.5)) == "good"


# ---------- prompt ----------
def test_prompt_contient_les_dossiers_et_la_reclamation(rag):
    p = rag.build_prompt("My bank charged fees", cas(0.8), "good")
    assert "[CASE 100000]" in p and "My bank charged fees" in p


def test_avertissement_present_seulement_si_rapprochement_faible(rag):
    assert "weakly similar" in rag.build_prompt("q", cas(0.65), "weak")
    assert "weakly similar" not in rag.build_prompt("q", cas(0.8), "good")


def test_prompt_exige_les_quatre_sections_et_les_marqueurs(rag):
    p = rag.build_prompt("q", cas(0.8), "good")
    for titre in ["**1. Résumé**", "**2. Dossiers similaires**", "**3. Pistes de traitement**", "**4. Réponse au client**"]:
        assert titre in p
    assert "(supported by Case ID)" in p and "(general suggestion, not from the cases)" in p


def test_prompt_interdit_d_inventer(rag):
    assert "Never invent" in rag.build_prompt("q", cas(0.8), "good")


def test_rapport_sans_cas_a_les_quatre_sections_et_aucun_brouillon(rag):
    r = rag.rapport_sans_cas()
    for n in "1234":
        assert f"**{n}." in r
    assert r.strip().endswith("**4. Réponse au client**")


# ---------- script d'évaluation ----------
@pytest.fixture(scope="module")
def evaluate(rag):
    import sys
    ancien = sys.modules.get("rag")
    sys.modules["rag"] = rag  # evaluate.py fait `from rag import ...`
    try:
        yield charger("evaluate_reel", "evaluation/evaluate.py")
    finally:
        if ancien is not None:
            sys.modules["rag"] = ancien
        else:
            sys.modules.pop("rag", None)


def test_extraction_des_pistes_citees(evaluate):
    rapport = (
        "**3. Pistes de traitement**\n"
        "- Vérifier les frais (supported by CASE 6665747).\n"
        "* Expliquer l'origine (supported by Cases 2941336 and 3480170)\n"
        "- Examiner le compte (general suggestion, not from the cases).\n"
    )
    pistes = evaluate.extract_claims(rapport)
    assert len(pistes) == 2
    assert pistes[0]["ids"] == ["6665747"]
    assert pistes[1]["ids"] == ["2941336", "3480170"]
    assert "supported" not in pistes[0]["text"]


def test_lecture_de_la_reponse_du_juge(evaluate):
    assert evaluate.parse_judge('```json\n[{"n":1,"supported":true},{"n":2,"supported":false}]\n```') == {1: True, 2: False}
    assert evaluate.parse_judge("pas du json") is None
