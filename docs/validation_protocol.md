# Validation Protocol — Âme Artificielle

## 1. Principe

La validation doit séparer **trois questions différentes** :

1. Le moteur est-il techniquement cohérent et reproductible ?
2. Le Soul Snapshot reproduit-il de manière crédible une personnalité documentée ?
3. Les couches hypothétiques comme la carte natale ou la numérologie ajoutent-elles un pouvoir prédictif mesurable ?

Une réussite dans une question ne valide pas automatiquement les autres.

---

# A. Validation du moteur causal

## A1. Déterminisme structurel

Avec :

- même snapshot ;
- même stimulus structuré ;
- même configuration ;

le `ReactionState` doit être identique en mode déterministe.

## A2. Invariants

Tester :

- snapshot non modifié ;
- propagation bornée ;
- inhibition fonctionnelle ;
- renforcement fonctionnel ;
- traitement des cycles ;
- ordre stable ;
- trace des chemins actifs.

## A3. Tests contrefactuels

Supprimer ou modifier un mécanisme du graphe et vérifier que la réaction change dans la direction prévue.

---

# B. Validation de fidélité de personnalité

## B1. Données

Pour chaque sujet :

- sources biographiques datées ;
- échantillons de langage lorsque disponibles ;
- événements connus ;
- snapshots par périodes lorsque nécessaire ;
- ensemble de situations de test non utilisées pour la construction.

## B2. Tests aveugles

Exemples :

### Matching de réactions

Présenter aux évaluateurs plusieurs réactions possibles et demander laquelle ressemble le plus au sujet.

### Identification de persona

Générer des réponses à partir de plusieurs snapshots anonymisés et tester si des évaluateurs peuvent identifier le bon sujet au-dessus du hasard.

### Comparaison par âge

Pour une même personne, tester si les réactions générées à partir de `John@20` et `John@50` reflètent les différences biographiques documentées.

## B3. Métriques

- accuracy top-1 ;
- préférence pairwise ;
- score moyen de fidélité ;
- accord inter-évaluateurs ;
- calibration ;
- ablation de mécanismes.

---

# C. Protocole McCormick — natal chart / numérologie

## C1. Hypothèse

> Un modèle utilisant une carte du ciel anonymisée ou une signature numérologique peut prédire certains aspects d’un profil de personnalité au-delà d’un baseline approprié.

## C2. H0 / H1

- **H0** : aucune amélioration au-delà du hasard ou du baseline sans ces features.
- **H1** : amélioration reproductible et statistiquement significative.

## C3. Contrôles

- anonymisation stricte ;
- aucune fuite biographique ;
- randomisation des candidats ;
- holdout final ;
- baseline aléatoire ;
- baseline démographique lorsque pertinente ;
- modèle identique sans features astrologiques/numérologiques ;
- ablations par famille de features.

## C4. Matching K-choix

Pour chaque carte ou signature :

1. sélectionner K profils candidats ;
2. inclure le profil correct ;
3. mélanger l’ordre ;
4. produire classement + confiance ;
5. répéter sur plusieurs ensembles de candidats.

Performance attendue au hasard : `1/K`.

## C5. Statistiques

- test binomial pour top-1 ;
- permutation test ;
- bootstrap pour intervalles de confiance ;
- Brier/log-loss pour calibration ;
- correction multi-tests si plusieurs variantes sont explorées.

---

# D. Validation des transformations biographiques

Lorsqu’un passage entre deux snapshots attribue un changement à un événement :

- vérifier que l’événement est documenté ;
- distinguer fait biographique et interprétation causale ;
- permettre plusieurs hypothèses causales ;
- tester l’ablation de la transformation ;
- documenter le niveau de confiance.

---

# E. Traçabilité

Chaque essai doit enregistrer :

```text
snapshot_id
runtime_pack_id si utilisé
engine_version
activation_rules_version
projection_version
stimulus_hash
seed si pertinent
renderer_version
hypothesis_layers_enabled
output
metrics
```

---

# F. Critère général de réussite

Le projet est renforcé lorsque :

- le moteur est reproductible ;
- les snapshots produisent des différences évaluables et cohérentes ;
- les mécanismes explicatifs survivent aux ablations ;
- les hypothèses symboliques montrent, si elles sont conservées, une valeur prédictive au-delà de contrôles adaptés.

Une absence d’effet dans la partie astrologique ou numérologique n’invalide pas nécessairement l’architecture générale du graphe psycho-causal ; elle invalide ou affaiblit la couche testée.
