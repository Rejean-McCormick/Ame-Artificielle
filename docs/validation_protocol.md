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

## A4. Situation, évaluation et réponse

À snapshot et configuration fixes, rejouer des situations qui diffèrent par une caractéristique observable. À événement et configuration fixes, comparer les appréciations produites par deux états biographiques ou par deux variantes d'une règle de réévaluation. Vérifier les points d'entrée, les sources de l'appréciation et les effets sur les tendances. Une ablation de l’intégration approche–évitement permet aussi de vérifier quelles tendances restent actives sans réponse intégrée. [Alignement théorique](theoretical_alignment.md#connaissances-évaluation-et-régulation)

Un profil de réactions simulées doit signaler les scénarios retenus, leur couverture et le nombre de cas de chaque catégorie. Des répétitions à configuration identique vérifient le déterminisme. La variation d'un profil se lit sur des scénarios distincts, avec leurs conditions et leur pondération. [Fleeson, 2001](https://pubmed.ncbi.nlm.nih.gov/11414368/)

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

## B4. Comparaison sur des observations réservées

Figer les snapshots avant l'évaluation et réserver des épisodes comparables dont les réactions ont été recueillies indépendamment. Consigner les caractéristiques observables d'une scène, l'appréciation rapportée par la personne et sa réaction. Garder l'origine d'une appréciation éditoriale ou inférée. Pour un épisode historique, la date d'une source, sa perspective et les divergences entre témoins déterminent ce qu'elle permet d'établir. [Cervone, 2004](https://pubmed.ncbi.nlm.nih.gov/14756593/) · [Snapshots biographiques](snapshots_biographiques.md)

Observer plusieurs épisodes par catégorie pour évaluer un profil conditionnel. Comparer les tendances simulées aux réactions réservées et mesurer l'accord des annotateurs, avec des références qui disposent des mêmes données biographiques. Une comparaison peut opposer le graphe mis à l'épreuve à un modèle de traits agrégés ou à un modèle qui prédit la réaction la plus fréquente de chaque situation. Les mesures de fidélité décrivent le corpus et les conditions de cette étude. [Shoda, Mischel et Wright, 1994](https://pubmed.ncbi.nlm.nih.gov/7965613/) · [Fleeson et Jayawickreme, 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4472377/)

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

Pour comparer les versions sans numérologie, standard et inversée, figer le graphe de base, les scénarios, les règles et la méthode de classement. Utiliser les mêmes candidats pour les trois versions et conserver le corrigé chez un évaluateur séparé jusqu'au verrouillage des classements. Comparer des groupes de contexte linguistique et démographique proches, puis vérifier le résultat avec des signatures permutées dans ces groupes. Des résumés biographiques reconnaissables peuvent révéler l'identité malgré le retrait des noms. [Règle pilote et encodage](numerology_pipeline.md) · [Yahagi, prépublication 2026](https://sciety.org/articles/activity/10.31234/osf.io/gm82t_v1)

## C4. Matching K-choix

Pour chaque carte ou signature :

1. sélectionner K profils candidats ;
2. inclure le profil correct ;
3. mélanger l’ordre ;
4. produire classement + confiance ;
5. répéter sur plusieurs ensembles de candidats.

Performance attendue au hasard : `1/K`.

## C5. Statistiques

- test binomial pour le top-1 lorsque les essais sont indépendants et de même probabilité sous le hasard
- permutation test ;
- bootstrap pour intervalles de confiance ;
- Brier/log-loss pour calibration ;
- correction multi-tests si plusieurs variantes sont explorées.

Lorsque les mêmes sujets réapparaissent dans plusieurs tirages, comparer les variantes par écarts appariés et tenir compte des répétitions au niveau du sujet. Figer le critère principal et le plus petit gain pertinent avant le test. Les mesures de calibration nécessitent des probabilités définies pour les choix évalués.

## C6. Portée empirique

Un test de la règle d’EL réclame des cibles comportementales indépendantes, une couverture suffisante des chiffres étudiés et des prédictions verrouillées avant la cotation. Genovese teste le chiffre de naissance chez des lauréats et Yahagi étudie des trajectoires publiques. Le pilote EL porte sur le nombre d’expression inversé et la recherche de précisions dans une situation ambiguë. [Genovese, 2017](https://www.jasnh.com/pdf/Vol13-No2-article2.pdf) · [Yahagi, prépublication 2026](https://sciety.org/articles/activity/10.31234/osf.io/gm82t_v1) · [Règle pilote](numerology_pipeline.md#règle-pilote-implémentée)

---

# D. Validation des transformations biographiques

Lorsqu’un passage entre deux snapshots attribue un changement à un événement :

- vérifier que l’événement est documenté ;
- distinguer fait biographique et interprétation causale ;
- permettre plusieurs hypothèses causales ;
- tester l’ablation de la transformation ;
- documenter le niveau de confiance.

Une séquence d'épisodes documentés permet d'éprouver l'idée qu'un changement s'est consolidé avec le temps. Le récit que la personne fait de ces épisodes est une source sur le sens qu'elle leur donne. L'observation du comportement avant et après la transition porte sur l'évolution des réactions. Conserver ces deux provenances permet de discuter les explications en concurrence. [Wrzus et Roberts, 2017](https://journals.sagepub.com/doi/10.1177/1088868316652279) · [McAdams et Pals, 2006](https://pubmed.ncbi.nlm.nih.gov/16594837/)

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

Pour les cas conditionnés par la situation, joindre aussi la composition du jeu de scénarios, les références des observations retenues et les sources des évaluations éditoriales. Les prédictions verrouillées, les observations et le corrigé d'appariement disposent de fichiers ou de rôles d'accès distincts pendant l'essai.

---

# F. Critère général de réussite

Le projet est renforcé lorsque :

- le moteur est reproductible ;
- les snapshots produisent des différences évaluables et cohérentes ;
- les mécanismes explicatifs survivent aux ablations ;
- les hypothèses symboliques montrent, si elles sont conservées, une valeur prédictive au-delà de contrôles adaptés.

Une absence d’effet dans la partie astrologique ou numérologique n’invalide pas nécessairement l’architecture générale du graphe psycho-causal ; elle invalide ou affaiblit la couche testée.
