# Protocole McCormick — natal chart / numérologie

## Statut

Sous-protocole expérimental de `docs/validation_protocol.md`.

Son objectif est uniquement de tester la valeur prédictive des couches **carte natale / numérologie**. Il ne sert pas à valider à lui seul l’architecture générale du Soul Graph.

---

## 1. Hypothèse

> Des features dérivées d’une carte du ciel anonymisée ou d’une signature numérologique permettent de prédire certains aspects d’un profil de personnalité au-delà d’un baseline approprié.

- **H0** : pas d’amélioration reproductible au-delà du hasard ou du baseline sans ces features.
- **H1** : amélioration reproductible et statistiquement significative.

---

## 2. Données

Pour chaque sujet :

- `subject_id` anonymisé ;
- features natal chart et/ou numérologiques ;
- profil biographique indépendant ;
- snapshot ou projection de personnalité construit sans fuite des features testées ;
- période de vie explicitée lorsque nécessaire.

Les noms, lieux révélateurs, biographies et indices directs doivent être retirés de l’entrée de matching.

---

## 3. Matching K-choix

Pour chaque entrée :

1. choisir une carte/signature anonymisée ;
2. sélectionner K profils candidats, dont le vrai ;
3. randomiser l’ordre ;
4. demander un classement et un score de confiance ;
5. répéter sur plusieurs tirages de candidats.

Baseline aléatoire top-1 :

```text
1 / K
```

---

## 4. Contrôles

Comparer au minimum :

- hasard ;
- modèle sans features natal chart / numérologie ;
- heuristique simple ;
- ablations par famille de features ;
- variantes standard vs inversée si la numérologie est testée.

Prévoir un holdout final non utilisé pendant la conception des règles.

---

## 5. Métriques

- top-1 accuracy ;
- top-k accuracy ;
- Brier score ou log-loss pour la confiance ;
- permutation test ;
- test binomial ;
- intervalle de confiance bootstrap ;
- taille d’effet par rapport au baseline.

---

## 6. Interprétation

Une performance supérieure au hasard ne démontre pas automatiquement une causalité astrologique ou métaphysique. Elle indique seulement qu’un ensemble de features et une méthode de mapping possèdent un signal prédictif dans le protocole utilisé.

Inversement, un résultat nul affaiblit cette couche hypothétique sans invalider nécessairement le modèle général du graphe psycho-causal.

---

## 7. Reproductibilité

Journaliser :

```text
dataset_version
feature_extractor_version
mapping_version
model_version
prompt_version si applicable
seed
candidate_set
input_hash
prediction
confidence
```

Les sorties détaillées utilisent `experiments/results_template.csv` ou un format versionné équivalent.
