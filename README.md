# EL — Artificial Soul Engine / Âme Artificielle

**EL** est un projet expérimental visant à représenter une personnalité humaine comme un **graphe psycho-causal sémantique** et à calculer des réactions cohérentes à partir d’un état déterminé de cette personnalité.

Le projet ne prétend pas créer une âme réelle ni démontrer qu’un système artificiel ressent des émotions. Il cherche à **reproduire fonctionnellement certains mécanismes** : croyances, associations, valeurs, souvenirs, dispositions, réévaluation intellectuelle, états affectifs et réactions.

## Architecture en une phrase

```text
Soul Basis
  -> Soul Snapshot immuable
  -> stimulus
  -> Activation Graph transitoire
  -> interprétation / affect / intention
  -> réaction
```

Un Soul Snapshot peut représenter la même personne à un âge précis. Le moteur **ne modifie pas automatiquement le snapshot** pendant la conversation. Les changements biographiques sont décrits explicitement dans un nouveau snapshot.

## Concepts principaux

- **Soul Basis** : ontologie commune des mécanismes possibles — métaphore du « blanc ».
- **Soul Graph** : graphe sémantique de mécanismes psycho-causaux.
- **Soul Snapshot** : représentation immuable d’un sujet pendant une période.
- **Biographical Transformation** : explication structurée du passage entre snapshots.
- **Activation Graph** : état temporaire calculé pour un stimulus.
- **TraitVector** : projection dérivée du graphe, utile pour comparaison et UI mais non constitutive de l’âme.
- **Charte 1→9** — lecture des composantes actives, de leur tonalité et du foyer d’attention.
- **Numérologie / natal chart** : sources d’hypothèses de dispositions, à distinguer des observations et à tester.

## Âme, intellect, personnalité

Dans le vocabulaire du projet :

- l’**âme** représente l’organisation profonde des dispositions ;
- l’**intellect** représente perception, catégorisation, raisonnement et réévaluation ;
- la **personnalité** est leur manifestation observable en interaction avec l’histoire et le contexte.

### Neuf niveaux actifs en parallèle

L’âme est conçue comme un ensemble d’instruments qui jouent en même temps. Chaque niveau a sa tonalité affective et son degré d’activation. L’attention rend certaines composantes de cet état plus accessibles au sujet, tandis que les autres peuvent continuer à influer sur sa réaction. Le **niveau d’ancrage habituel** appartient au snapshot. Le **foyer momentané** appartient à la situation ou à la scène. [Charte 1→9 et modèle intérieur](docs/interpolation_axis.md)

## Kristal v5

L’intégration proposée utilise Kristal comme couche de représentation et de provenance des Soul Snapshots. Le projet prévoit un profil applicatif `kristal.v5:soul-graph` pour typer les nœuds, relations et qualificateurs psycho-causaux.

Kristal stocke et rend le graphe inspectable. Le **Soul Causal Engine** exécute la propagation d’activation. Les deux responsabilités restent séparées.

Voir :

- `docs/definition_operationnelle.md`
- `docs/soul_graph_schema.md`
- `docs/engine_spec.md`
- `docs/snapshots_biographiques.md`
- `docs/kristal_integration.md`
- `docs/validation_protocol.md`

## Couches symboliques

Le projet conserve la charte 1→9, les chakras, la numérologie pythagoricienne inversée et les branes comme couches de lecture ou générateurs d’hypothèses. Elles ne sont pas présentées comme des validations scientifiques par définition.

## Sécurité

La sécurité de l’application est une **couche externe** au modèle de personnalité. Une règle de sécurité peut limiter une sortie, mais elle ne doit pas être confondue avec la compassion, la morale ou la causalité interne du personnage simulé.

## Statut du code

Le moteur Soul Graph est maintenant implémenté dans `src/` comme référence minimale : snapshots immuables, propagation causale bornée, inhibition, affect dérivé, transformations biographiques explicites, projections de traits, propositions symboliques et adaptateur Kristal.

Les anciens utilitaires de `TraitVector` et d'interpolation 1→9 sont conservés comme projections/compatibilité. `src/ethics.py` est déprécié au profit de `src/safety.py`, qui est externe à la personnalité.

Voir `docs/code_reference.md` et `examples/john_doe_snapshots.py`.

## Références et alignement

[L’alignement théorique](docs/theoretical_alignment.md) relie le modèle aux travaux sur les signatures comportementales, l’évaluation en situation, la réévaluation émotionnelle et le développement de la personnalité. Il décrit aussi le statut des correspondances symboliques et les études pertinentes pour la numérologie.

Les résultats BFI-2 et IPIP-NEO-120 déjà cotés peuvent être importés dans un snapshot avec leur échelle et leur provenance. Une règle facultative permet d’utiliser une mesure comme la prudence C6 pour ajuster le délai de réponse simulé. [Guide d’import des tests de personnalité](docs/personality_assessments.md)

## Gabarits de personnalités publiques

Chaque gabarit associe un profil de comportement public à un corpus Kristal v5 propre à la personne et borné dans le temps. Les profils référencent les observations qui motivent chaque mécanisme. Le corpus distingue les déclarations publiques des faits publics documentés et conserve leurs sources. [Données éditables et corpus](examples/data/public_figures/) · [Intégration Kristal](docs/kristal_integration.md#corpus-de-connaissances-des-gabarits-publics)

| Duo ou profil | Date de coupure | Sujet partagé |
| --- | --- | --- |
| Obama et Poutine | 28 septembre 2015 | Syrie et diplomatie |
| Trump | 18 août 2025 | Négociation et sécurité |
| Steve Jobs et Bill Gates | 29 mai 2007 | Informatique personnelle et ouverture d’une plateforme |
| René Lévesque et Pierre Elliott Trudeau | 20 mai 1980 | Avenir politique du Québec |
| Michael Jackson et Lady Gaga | 31 mai 2009 | Conception d’une performance scénique |
| Nelson Mandela et F. W. de Klerk | 10 décembre 1993 | Transition démocratique |
| Jane Goodall et David Attenborough | 26 février 2020 | Conservation |

Pour afficher les identifiants, dates et tailles des corpus dans la bibliothèque, exécuter `python -X utf8 -m examples.public_figures_meeting --list`. Les gabarits Jobs et Gates s'arrêtent avant l'entretien commun du 30 mai 2007. Sa transcription reste disponible comme source de comparaison extérieure aux deux corpus. [Entretien D5](https://allthingsd.com/20070531/d5-gates-jobs-transcript/)

```bash
python -X utf8 -m examples.public_figures_meeting
```

La scène fictive se joue après les deux allocutions à l’ONU du 28 septembre 2015. Obama et Poutine répondent chacun avec leur corpus, puis reçoivent la proposition simulée de l’autre comme événement de dialogue. La sortie indique la proposition, l’assertion mobilisée et sa source. [Allocution d’Obama](https://obamawhitehouse.archives.gov/the-press-office/2015/09/28/remarks-president-obama-united-nations-general-assembly) · [Allocution de Poutine](https://documents.un.org/doc/undoc/gen/n15/292/65/pdf/n1529265.pdf#page=25)

### Scène Jobs–Gates

```bash
python -X utf8 -m examples.jobs_gates_platform
```

Un partenaire demande à élargir son accès à une plateforme. Chaque profil a deux options de départ à égalité. À faits et corpus identiques, déplacer le foyer d’attention de Gates change la proposition transmise à Jobs. Jobs module alors sa réponse selon ce qu’il a reçu. Un tour de contrôle reproduit la phase de réponse sans proposition transmise. L’option `--json` donne les scores, les conditions observées, les trajectoires et les sources de chaque option. [Comparaison qualitative avec l’entretien D5](docs/jobs_gates_d5.md)

La scène affiche aussi un délai de décision simulé. Le rythme et la sensibilité à l’hésitation sont réglés dans chaque profil pour la démonstration. Un rapprochement des scores augmente progressivement le délai. Les options `--urgency` et `--complexity` modifient les conditions du tour sur une échelle de 0 à 1. [Calcul du délai](docs/engine_spec.md#délai-de-réponse-simulé)

### Simulations en lot

```bash
python -X utf8 -m examples.public_figure_matrix --output ./resultats-scenarios
```

La matrice parcourt les paires de la bibliothèque, les sujets traitables sans faits de scénario supplémentaires, les deux ordres de parole et dix options de focus par personne, dont le focus par défaut. Les règles de réponse peuvent ouvrir un sujet de suivi après une proposition de l’autre participant. Les agendas dont toutes les règles exigent des faits de scénario sont traités dans leur démo dédiée. Chaque corpus reste associé à la date de coupure de sa personne. Les échanges entre périodes portent un repère distinct.

Le lot produit un rapport en français, un bilan structuré et un CSV compressé avec les prises de parole et leurs sources. Des cas transversaux posent aussi une même question à deux profils qui y répondent à partir de leurs domaines documentés. [Cas sélectionnés](examples/data/public_figure_scenarios.json)

## Démonstration

```bash
python -X utf8 -m examples.john_doe_snapshots
```

John rencontre une personne du groupe X dans deux contextes observés, à 20 et à 35 ans. Le rapport distingue les faits transmis au moteur, les évaluations de John et les tendances qu’elles produisent. À 35 ans, le souvenir de Bob atténue la perception de menace quand des témoins sont présents et qu’aucun geste menaçant n’est signalé. La signature comportementale résume la variation simulée entre les deux scénarios. La démo comporte aussi un exemple de rencontre ambiguë avec et sans la règle numérologique expérimentale.

## Scène évolutive

```bash
python -X utf8 -m examples.john_doe_scene
```

La démonstration suit une rencontre de John tour par tour. L'appelant rapporte la réponse de son interlocuteur et les indices observés. Deux branches rejouent le même début de scène avec une explication corroborée ou une explication qui reste à confirmer. La comparaison avec un snapshot dont le souvenir de Bob a été retiré montre la contribution de ce souvenir dans la simulation.

`start_scene()` ouvre un état temporaire associé au snapshot. `advance_scene()` produit un nouvel état avec l'historique et les changements d'évaluation du dernier tour. L'appelant conserve cet état pour poursuivre ou réutilise un état antérieur pour explorer une autre réponse. Un changement biographique passe par la création explicite d'un snapshot distinct. [API et exemple de branchement](docs/code_reference.md#scène-évolutive) · [Spécification](docs/engine_spec.md#91-scène-évolutive)

## Démonstration du foyer d’attention

```bash
python -X utf8 -m examples.john_doe_focus
```

La démonstration compare deux foyers d’attention dans une même situation. Face à une invitation à parler, l’évitement domine quand le foyer de John est à la racine. L’approche domine quand son attention se déplace vers le cœur. `reaction_state.inner_state` expose les neuf niveaux avec leur repère corporel, et `conscious_levels` indique ceux qui sont actifs et accessibles au personnage selon le modèle. [Projection et règles du foyer](docs/interpolation_axis.md)
