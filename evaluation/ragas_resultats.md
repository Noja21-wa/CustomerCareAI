# Résultats RAGAS

- Réclamations évaluées : **3** sur 3 (garde-fou « aucun cas » : 0)
- Modèle juge : `gemini-3.5-flash-lite` · embeddings : `gemini-embedding-001` · ragas 0.4.x

## Moyennes par métrique

| Métrique | Moyenne | Échantillons notés |
|---|---|---|
| Faithfulness (fidélité aux dossiers) | 0.77 | 3 |
| Answer relevancy (pertinence de la note) | 0.77 | 3 |
| Context precision (classement des dossiers) | 0.38 | 3 |
| Context recall (couverture des dossiers) | 1.00 | 3 |

## Par langue

| Langue | Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|---|
| EN (1) | 0.71 | 0.76 | 0.00 | 1.00 |
| FR (1) | 0.75 | 0.77 | 0.81 | 1.00 |
| Darija (1) | 0.83 | 0.79 | 0.33 | 1.00 |

## Détail par réclamation

| # | Langue | Confiance | Faithfulness | Relevancy | Precision | Recall |
|---|---|---|---|---|---|---|
| 1 | EN | good | 0.71 | 0.76 | 0.00 | 1.00 |
| 2 | FR | good | 0.75 | 0.77 | 0.81 | 1.00 |
| 3 | Darija | good | 0.83 | 0.79 | 0.33 | 1.00 |

## Comment lire ces résultats

- **Faithfulness** : part des affirmations de la note soutenues par les dossiers. Elle est volontairement < 1 quand l'assistant ajoute une « suggestion générale » (signalée « hors dossiers » dans l'interface).
- **Answer relevancy** : mesure par embeddings si la note répond à la réclamation ; elle dépasse rarement 0,9 même pour une bonne réponse.
- **Context precision / recall** : calculées avec une *référence minimale* (le thème attendu), écrite par nous, pas par un expert. Elles mesurent surtout si les dossiers retrouvés sont du bon thème.
- Le juge est un modèle Gemini : ses verdicts varient d'une exécution à l'autre, et avec peu d'échantillons une seule erreur déplace nettement la moyenne.