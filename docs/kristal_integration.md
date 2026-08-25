# Intégration Kristal v5 — Soul Graph

## 1. Objectif

Utiliser Kristal v5 pour rendre un Soul Snapshot :

- structuré ;
- content-addressed ;
- traçable ;
- interrogeable ;
- portable ;
- capable de conserver des assertions de statuts différents sans les confondre.

Kristal ne calcule pas la psychologie. Le Soul Causal Engine le fait.

---

## 2. Boundary

```text
sources
  -> construction / extraction
  -> Structured Epistemic State
  -> Kristal artifact / Runtime Pack
  -> Soul Causal Engine
```

Les données biographiques peuvent entrer directement dans un Structured Epistemic State. Claim-IR reste utile lorsqu’un extracteur automatique propose des assertions à normaliser.

---

## 3. Profil applicatif proposé

```text
profile_id = kristal.v5:soul-graph
```

Ce profil doit déclarer :

- le vocabulaire de nœuds ;
- les prédicats ;
- les qualificateurs ;
- le mapping JSON-LD/RDF optionnel ;
- les règles d’identité des assertions ;
- les projections du snapshot ;
- les champs nécessaires au runtime causal.

Il ne doit pas changer les sémantiques centrales de Kristal concernant validation, certitude, provenance ou autorité.

---

## 4. Mapping conceptuel

| Âme Artificielle | Kristal v5 |
|---|---|
| Soul Snapshot | Structured Epistemic State / artifact dérivé |
| proposition sur le sujet | assertion |
| période de validité | scope.time_window + qualifier de profil si nécessaire |
| source biographique | provenance / source refs |
| hypothèse numérologique | assertion `hypothesis` ou mode symbolique approprié |
| confiance dans la donnée | certainty metadata |
| changement de snapshot | nouvel état / nouvel identifiant |
| graphe pour runtime | projection/export/Runtime Pack spécialisé |

---

## 5. Force psychologique et statut épistémique

Exemple :

```text
John croit très fortement B
```

peut être représenté avec une propriété de profil :

```text
soul:belief_strength = 0.95
```

mais si nous ne possédons qu’une source indirecte :

```text
certainty_level = low
```

Le système doit préserver les deux dimensions.

---

## 6. Désaccord et multiplicité

Deux sources peuvent attribuer des mécanismes différents à la même personne.

Kristal doit conserver le désaccord au lieu de fusionner automatiquement :

```text
source A -> John possède B
source B -> John ne possède pas B
```

Une politique de construction du snapshot peut ensuite choisir :

- conserver les deux ;
- sélectionner une source ;
- marquer l’incertitude ;
- produire plusieurs forks de snapshot.

---

## 7. Symbolique et hypothèses

La numérologie, la carte natale et les branes doivent rester explicitement marquées comme :

- hypothèse ;
- modèle symbolique ;
- déclaration de méthode ;
- ou autre statut compatible avec le profil.

Leur présence dans un artefact ne leur confère pas une validation physique universelle.

---

## 8. Runtime Pack

Le Runtime Pack peut contenir une projection optimisée :

- table de nœuds ;
- table de relations ;
- index par prédicat ;
- index lexical ;
- embeddings pré-calculés optionnels ;
- métadonnées de snapshot ;
- projections de traits optionnelles.

Le moteur causal peut ainsi fonctionner hors ligne sans exiger un endpoint SPARQL ou un LLM distant.

---

## 9. Reproductibilité

Pour un mode déterministe, la configuration de runtime doit déclarer notamment :

```text
profile_version
activation_rules_version
thresholds
decay
max_steps
conflict_policy
semantic_index_version
trait_projection_version
```

La réaction textuelle peut rester non déterministe si un renderer génératif est utilisé, mais le **ReactionState causal** devrait pouvoir être reproduit indépendamment.
