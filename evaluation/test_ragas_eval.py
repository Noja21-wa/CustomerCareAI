"""Tests des fonctions pures de evaluation/ragas_eval.py (aucun appel à Gemini).
Ignorés automatiquement si RAGAS n'est pas installé dans l'environnement courant."""
import importlib.util
import pathlib

import pytest

pytest.importorskip("ragas")
pytest.importorskip("openai")

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def rg():
    spec = importlib.util.spec_from_file_location("ragas_eval_test", ROOT / "evaluation" / "ragas_eval.py")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as e:
        pytest.skip(f"ragas_eval.py impossible à charger ici : {e}")
    return module


REPORT = """**1. Résumé**
Le client conteste un retard de paiement.

**2. Dossiers similaires**
* [CASE 111111] - clos

**3. Pistes de traitement**
* Demander la vérification (supported by CASE 111111)
* Mettre à jour le profil (general suggestion, not from the cases)

**4. Réponse au client**
Bonjour, nous examinons votre dossier."""


def test_la_note_de_l_agent_garde_resume_et_pistes(rg):
    note = rg.agent_note(REPORT)
    assert "retard de paiement" in note
    assert "- Demander la vérification" in note
    assert "- Mettre à jour le profil" in note


def test_la_note_retire_les_marqueurs_et_le_brouillon(rg):
    note = rg.agent_note(REPORT)
    assert "supported by" not in note and "general suggestion" not in note
    assert "Bonjour" not in note and "dossiers similaires" not in note.lower()


def test_format_inattendu_garde_le_texte_complet(rg):
    assert rg.agent_note("Texte libre sans sections").startswith("Texte libre")


def test_selection_alterne_les_langues(rg):
    items = [("EN", "a", [], False)] * 3 + [("FR", "b", [], False)] * 3 + [("Darija", "c", [], False)] * 3
    assert rg.select(items, 6) == [0, 3, 6, 1, 4, 7]
    assert rg.select(items, 2) == [0, 3]
    assert len(rg.select(items, 99)) == 9


@pytest.mark.parametrize("message, attendu", [
    ("Quota exceeded for metric GenerateRequestsPerDayPerProjectPerModel-FreeTier", True),
    ("You exceeded your current quota, requests per day", True),
    ("rate limit reached, retry in 20s (per minute)", False),
    ("connection reset", False),
])
def test_detection_du_quota_journalier(rg, message, attendu):
    assert rg.is_daily_quota(Exception(message)) is attendu


def test_contextes_au_format_du_prompt_et_tronques(rg):
    cas = [{"text": "x" * 2000, "similarite": 0.8,
            "meta": {"complaint_id": "42", "product": "P", "issue": "I", "response": "Closed"}}]
    ctx = rg.context_strings(cas)[0]
    assert ctx.startswith("[CASE 42] Product: P | Issue: I | Company response: Closed")
    assert ctx.endswith("x" * 1200)


def test_reference_minimale_utilise_le_theme_attendu(rg):
    assert "Debt collection" in rg.reference_for(["Debt collection", "autre"])


def test_moyenne_ignore_les_valeurs_manquantes(rg):
    assert rg.mean([1.0, None, 0.5]) == (0.75, 2)
    assert rg.mean([None]) == (None, 0)
    assert rg.fmt(None) == "n/a" and rg.fmt(0.5) == "0.50"