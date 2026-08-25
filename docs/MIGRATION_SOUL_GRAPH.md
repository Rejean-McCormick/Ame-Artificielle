# Migration vers Soul Graph — état de l’implémentation

## 1. Objectif

Faire évoluer le prototype existant sans perdre les composants utiles.

---

## 2. Ancien -> nouveau

| Ancien concept | Nouveau rôle |
|---|---|
| `TraitVector` | projection dérivée du Soul Graph |
| `SoulState.mood` | état transitoire dans Activation Graph |
| `digit_axis` | projection topologique 1→9 |
| interpolation 2–8 | baseline / visualisation / heuristique secondaire |
| numérologie -> traits | numérologie -> hypothèses de dispositions |
| `src/ethics.py` dans le moteur | sécurité applicative externe |
| persona qui évolue en session | snapshot immuable + nouvelle version explicite |
| chaîne stimulus->réaction | graphe psycho-causal avec propagation bornée |

---

## 3. Ordre recommandé

### Phase 1 — données

1. définir `soul_graph_schema` ;
2. créer un fixture John Doe minimal ;
3. créer deux snapshots d’âges différents ;
4. produire une projection TraitVector compatible.

### Phase 2 — moteur

1. index sémantique ;
2. propagation activation/inhibition ;
3. trace ;
4. affect transitoire ;
5. réaction structurée.

### Phase 3 — Kristal

1. profil `kristal.v5:soul-graph` ;
2. mapping Structured Epistemic State ;
3. Runtime Pack ;
4. tests de stabilité.

### Phase 4 — couches symboliques

1. numérologie comme propositions ;
2. natal chart comme propositions ;
3. activation configurable de ces couches ;
4. protocoles d’ablation.

---

## 4. État actuel

La migration du noyau est réalisée : `src/engine.py` utilise désormais un `SoulSnapshot` immuable et délègue la propagation à `src/activation.py`. Les traits et l’interpolation 1→9 restent disponibles comme projections secondaires. La sécurité a été déplacée vers `src/safety.py`.

Restent principalement à approfondir : résolution sémantique avancée du stimulus, ontologie psycho-causale plus riche, renderer de voix/persona et validation empirique des couches symboliques.
