# CustomerCare AI

Assistant de traitement des réclamations clients basé sur le **RAG** (Retrieval-Augmented Generation).
Le client dépose une réclamation, l'agent lance une analyse qui retrouve les dossiers déjà traités
les plus proches, puis relit et envoie la réponse. Un tableau de bord aide le responsable qualité.

> Première version du README : à compléter avant la présentation.

## Les 3 espaces

| Espace | Rôle |
|---|---|
| Client | Déposer une réclamation, suivre son état avec un numéro (CC-1001…) |
| Agent | Boîte de réception, analyse RAG, brouillon de réponse à corriger puis envoyer |
| Qualité | Compteurs en direct et statistiques de l'historique |

## Fonctionnement (RAG)

1. **Retrieval** : la réclamation est transformée en vecteur (`gemini-embedding-001`) et comparée aux dossiers de ChromaDB.
2. **Augmentation** : les dossiers les plus proches sont ajoutés au prompt, avec leur issue réelle.
3. **Generation** : Gemini rédige une note pour l'agent et un brouillon de réponse.

Garde-fou : selon le meilleur score de similarité, la confiance est *bonne* (≥ 0,70), *faible* (0,62 à 0,70)
ou *aucune* (< 0,62, aucun appel à Gemini, l'agent traite manuellement). Seuils de départ, à valider sur plus d'exemples.

## Structure

```
server.py, rag.py     application (API FastAPI) et moteur RAG
static/index.html     interface web (client, agent, qualité)
pipeline/             préparation des données, à lancer dans l'ordre 01 à 05
evaluation/           évaluation, audit des résultats, expériences sur les langues
tests/                tests automatiques (pytest)
tools/                outils de dépannage (liste des modèles, test de la clé)
data/, chroma_db/     données et base vectorielle (non versionnées)
```

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copie `.env.example` en `.env` et mets ta clé Gemini (https://aistudio.google.com/apikey). Ne publie jamais ce fichier.

## Préparer les données (une seule fois)

Depuis la racine du projet :

```
python pipeline/01_extract_sample.py
python pipeline/02_explore.py
python pipeline/03_clean.py
python pipeline/04_charts.py
python pipeline/05_index_chroma.py
```

Le quota gratuit de Gemini est limité : si l'indexation s'arrête, relance la même commande plus tard, elle reprend où elle s'est arrêtée.

## Lancer l'application

```
python -m uvicorn server:app --reload
```

Puis ouvrir http://localhost:8000. Pour l'ouvrir depuis un téléphone sur le même Wi-Fi : ajouter `--host 0.0.0.0`
(l'application n'a pas de connexion, ne pas l'utiliser sur un réseau public).

## Tests et évaluation

```
python -m pytest -v                 tests automatiques, sans appel à Gemini
python evaluation/evaluate.py       évaluation chiffrée (appelle Gemini, reprend si le quota est atteint)
python evaluation/partial.py        résultats déjà obtenus
python evaluation/audit.py in3      relire les pistes citées d'une réclamation
python -m evaluation.exp_langues_1  expérience sur les langues
```

## Limites connues

- Données historiques américaines (CFPB), en anglais : le français et le darija sont comparés à des dossiers anglais.
- Les dossiers donnent l'issue des réclamations, pas des procédures. « D'après le dossier X » signifie
  « un cas semblable s'est terminé ainsi », pas « voici la procédure ».
- L'évaluation utilise un second modèle comme juge : son verdict est automatique, pas une vérité absolue.
- Pas d'authentification, et les numéros de suivi se suivent (un client pourrait deviner celui d'un autre).
- Les phrases en darija utilisées pour les essais n'ont pas été validées par un locuteur natif.
