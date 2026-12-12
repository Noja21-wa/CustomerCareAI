"""Tests du serveur : parcours client, agent et qualité, sans Gemini."""
import pytest
import server


# ---------- fonctions utilitaires ----------
@pytest.mark.parametrize("code, attendu", [
    ("CC-1001", 1), ("cc-1005", 5), ("1002", 2), ("  CC-1010 ", 10),
    ("CC-1000", None), ("abc", None), ("", None),
])
def test_parse_ref(code, attendu):
    assert server.parse_ref(code) == attendu


def test_ref_et_parse_ref_sont_inverses():
    assert server.parse_ref(server.ref(42)) == 42


def test_split_report_reconnait_les_quatre_sections():
    from conftest import REPORT
    r = server.split_report(REPORT)
    assert "retard de paiement" in r["summary"]
    assert "supported by CASE 111111" in r["steps"]
    assert r["draft"].startswith("Bonjour")
    assert "**" not in r["draft"]
    assert r["raw"] == ""


def test_split_report_garde_le_texte_brut_si_format_inattendu():
    r = server.split_report("Texte libre sans sections numérotées")
    assert r["raw"] == "Texte libre sans sections numérotées"
    assert r["draft"] == ""


# ---------- espace client ----------
def test_reclamation_trop_courte_refusee(client):
    assert client.post("/api/tickets", json={"text": "trop court"}).status_code == 400


def test_depot_donne_un_numero_de_suivi(client):
    r = client.post("/api/tickets", json={"name": "Sara", "text": "My bank charged me unfair overdraft fees."})
    assert r.status_code == 200
    assert r.json()["ref"] == "CC-1001"


def test_numeros_se_suivent(client):
    texte = {"text": "A debt collector keeps calling me every day."}
    refs = [client.post("/api/tickets", json=texte).json()["ref"] for _ in range(3)]
    assert refs == ["CC-1001", "CC-1002", "CC-1003"]


def test_suivi_numero_inconnu(client):
    assert client.get("/api/track/CC-9999").status_code == 404
    assert client.get("/api/track/n-importe-quoi").status_code == 404


# ---------- parcours complet ----------
def deposer(client, texte="I found an incorrect late payment on my credit report."):
    return client.post("/api/tickets", json={"name": "Sara", "text": texte}).json()["ref"]


def test_le_client_ne_voit_pas_le_brouillon_avant_l_envoi(client):
    ref = deposer(client)
    client.post("/api/agent/tickets/1/analyze")
    suivi = client.get(f"/api/track/{ref}").json()
    assert suivi["status"] == "processing"
    assert suivi["reply"] is None


def test_parcours_complet(client):
    ref = deposer(client)

    liste = client.get("/api/agent/tickets").json()
    assert liste[0]["status"] == "new"

    a = client.post("/api/agent/tickets/1/analyze")
    assert a.status_code == 200
    analyse = a.json()
    assert analyse["confidence"] == "good"
    assert len(analyse["cases"]) == 2
    assert analyse["draft"].startswith("Bonjour")

    detail = client.get("/api/agent/tickets/1").json()
    assert detail["status"] == "analyzed"
    assert detail["analysis"]["cases"][0]["id"] == "111111"

    assert client.post("/api/agent/tickets/1/send", json={"reply": "ok"}).status_code == 400
    envoi = client.post("/api/agent/tickets/1/send", json={"reply": "Bonjour, nous avons corrigé votre dossier."})
    assert envoi.status_code == 200

    suivi = client.get(f"/api/track/{ref}").json()
    assert suivi["status"] == "replied"
    assert "corrigé" in suivi["reply"]


def test_echec_de_gemini_laisse_la_reclamation_intacte(client, monkeypatch):
    deposer(client)

    def panne(_):
        raise RuntimeError("429 RESOURCE_EXHAUSTED")

    monkeypatch.setattr(server, "ask", panne)
    assert client.post("/api/agent/tickets/1/analyze").status_code == 503
    assert client.get("/api/agent/tickets/1").json()["status"] == "new"


def test_reanalyser_une_reclamation_repondue_garde_le_statut(client):
    deposer(client)
    client.post("/api/agent/tickets/1/analyze")
    client.post("/api/agent/tickets/1/send", json={"reply": "Réponse envoyée au client."})
    client.post("/api/agent/tickets/1/analyze")
    assert client.get("/api/agent/tickets/1").json()["status"] == "replied"


def test_reclamation_inexistante_cote_agent(client):
    assert client.get("/api/agent/tickets/99").status_code == 404
    assert client.post("/api/agent/tickets/99/analyze").status_code == 404
    assert client.post("/api/agent/tickets/99/send", json={"reply": "Une réponse assez longue."}).status_code == 404


# ---------- espace qualité ----------
def test_compteurs_du_tableau_de_bord(client):
    for _ in range(3):
        deposer(client)
    client.post("/api/agent/tickets/1/analyze")
    client.post("/api/agent/tickets/2/analyze")
    client.post("/api/agent/tickets/2/send", json={"reply": "Réponse envoyée au client."})
    live = client.get("/api/stats").json()["live"]
    assert live == {"new": 1, "analyzed": 1, "replied": 1}
