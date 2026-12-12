"""Configuration des tests : une fausse version de `rag` évite tout appel à Gemini (aucun quota consommé)."""
import sys
import types

import pytest

CASES = [
    {"text": "I disputed a late payment I never missed and the bureau refuses to remove it.",
     "meta": {"complaint_id": "111111", "product": "Credit reporting or other personal consumer reports",
              "issue": "Incorrect information on your report", "company": "EQUIFAX",
              "response": "Closed with explanation", "date": "2021-03-04"},
     "similarite": 0.81},
    {"text": "A 30 day late mark appears from a period of forbearance.",
     "meta": {"complaint_id": "222222", "product": "Credit reporting or other personal consumer reports",
              "issue": "Problem with a company's investigation into an existing problem", "company": "TransUnion",
              "response": "Closed with non-monetary relief", "date": "2023-08-19"},
     "similarite": 0.77},
]

REPORT = """**1. Résumé**
Le client conteste un retard de paiement sur son rapport de crédit.

**2. Dossiers similaires**
* [CASE 111111] - Closed with explanation

**3. Pistes de traitement**
* Demander la vérification auprès du créancier (supported by CASE 111111)
* Mettre à jour le profil si l'information est inexacte (general suggestion, not from the cases)

**4. Réponse au client**
Bonjour,
Nous examinons votre dossier et reviendrons vers vous.
Cordialement"""

fake = types.ModuleType("rag")
fake.ask = lambda q: (CASES, REPORT)
fake.confidence = lambda cas: "good"
fake.retrieve = lambda q, n_results=4: CASES
fake.build_prompt = lambda *a, **k: ""
fake.client = None
fake.GEN_MODEL = "fake"
sys.modules["rag"] = fake


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Application avec une base SQLite temporaire : les vraies réclamations ne sont jamais touchées."""
    import server
    from fastapi.testclient import TestClient

    monkeypatch.setattr(server, "DB_PATH", tmp_path / "test_tickets.db")
    server.init_db()
    return TestClient(server.app)
