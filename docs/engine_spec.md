# Engine Spec — Soul Causal Engine

## 0. Portée

Cette spécification remplace le modèle où la personnalité était principalement un `TraitVector` modulé par un axe 1–9.

Le moteur prend :

```text
SoulSnapshot + Stimulus + Context
```

et produit :

```text
ActivationGraph + ReactionState
```

sans modifier le snapshot.

---

## 1. Responsabilités

Le moteur doit :

1. charger un snapshot ;
2. analyser sémantiquement le stimulus ;
3. sélectionner des points d’entrée dans le graphe ;
4. propager une activation sur des relations autorisées ;
5. résoudre renforcements, inhibitions et conflits ;
6. appliquer les mécanismes intellectuels de réévaluation ;
7. dériver un état affectif transitoire ;
8. produire une intention et des tendances de réaction ;
9. exposer une trace explicable ;
10. laisser le snapshot inchangé.

---

## 2. Structures

### SoulSnapshot

```python
SoulSnapshot = {
    "person_id": str,
    "snapshot_id": str,
    "valid_during": dict,
    "graph_ref": str,
    "projection_refs": list[str],
    "metadata": dict,
}
```

Le graphe peut être chargé depuis un artefact Kristal ou une représentation locale équivalente.

### Stimulus

```python
Stimulus = {
    "text": str | None,
    "concepts": list[dict],
    "actors": list[dict],
    "events": list[dict],
    "context": dict,
}
```

### ActivationNode

```python
ActivationNode = {
    "node_id": str,
    "activation": float,
    "sources": list[str],
    "depth": int,
    "reasons": list[dict],
}
```

### ReactionState

```python
ReactionState = {
    "interpretations": list[dict],
    "active_paths": list[dict],
    "affective_state": dict,
    "intentions": list[dict],
    "reaction_tendencies": list[dict],
    "trace": dict,
}
```

---

## 3. Étape A — compréhension du stimulus

Le moteur produit un petit graphe du stimulus :

- entités ;
- concepts ;
- actions ;
- relations ;
- valence contextuelle lorsque explicitement dérivable ;
- ambiguïtés.

Cette étape peut être réalisée par un parseur, un modèle local ou un service externe, mais sa sortie doit être structurée.

---

## 4. Étape B — ancrage sémantique

Chaque concept du stimulus est relié à des nœuds candidats du Soul Graph.

Méthodes possibles :

- ID exact ;
- alias ;
- taxonomie ;
- index lexical ;
- embedding pré-calculé ;
- règles de résolution.

Le score de similarité sert à sélectionner les points d’entrée, pas à affirmer une causalité.

---

## 5. Étape C — propagation

Algorithme minimal :

```text
frontier <- entry nodes
repeat until frontier empty or max_steps:
    propagate activation over allowed causal predicates
    multiply by edge strength
    apply inhibition / reinforcement
    apply decay
    discard values below threshold
    merge competing contributions deterministically
```

Paramètres :

```text
max_steps
activation_threshold
default_decay
max_active_nodes
conflict_policy
ordering_policy
```

Avec paramètres identiques et même snapshot, le moteur devrait produire la même structure d’activation en mode déterministe.

---

## 6. Étape D — intellect et réévaluation

Les `IntellectualRule`, croyances explicites et relations `contradicts`, `confirms`, `triggers_reappraisal_of` peuvent modifier une activation initiale.

Cette étape est importante pour représenter :

- la maturité ;
- l’apprentissage déjà incorporé au snapshot ;
- les croyances corrigées ;
- la capacité d’inhiber une impulsion ;
- les conflits internes.

Elle n’édite pas le snapshot.

---

## 7. Étape E — affect

L’état affectif est dérivé du motif d’activation.

Un profil minimal peut produire :

```text
valence
arousal
approach_avoidance
attachment_activation
threat_activation
loss_activation
anger_activation
```

Puis, si nécessaire, une couche de classification peut associer ce motif à des étiquettes telles que peur, colère, joie ou jalousie.

L’étiquette émotionnelle est donc dérivée, pas injectée arbitrairement.

---

## 8. Étape F — réaction

Le moteur produit des tendances structurées :

```text
approach
avoid
confront
reassure
question
withdraw
protect
seek_information
```

La couche de rendu linguistique transforme ensuite ces tendances en texte cohérent avec :

- la voix de la personne ;
- son niveau de langage ;
- son époque ;
- son registre ;
- le contexte conversationnel.

Ces caractéristiques stylistiques peuvent provenir d’un profil de rendu distinct du Soul Graph causal.

---

## 9. Pas de mutation automatique

`react()` est une fonction pure vis-à-vis du snapshot :

```python
reaction = react(snapshot, stimulus, context)
assert snapshot_after == snapshot_before
```

Si un événement doit modifier la personnalité, un processus éditorial produit explicitement un nouveau snapshot.

---

## 10. Sécurité externe

Le pipeline applicatif peut être :

```text
stimulus
 -> application safety/input constraints
 -> Soul Causal Engine
 -> ReactionState
 -> renderer
 -> application safety/output constraints
 -> user
```

Les règles de sécurité n’utilisent pas la compassion ou d’autres traits du personnage comme substitut à une politique de sécurité.

`src/ethics.py` est maintenant un shim déprécié. La politique active se trouve dans `src/safety.py` et ne reçoit aucun trait de personnalité.

---

## 11. Rôle des modules existants

- `src/numerology.py` : générateur de features/hypothèses, non moteur principal.
- `src/ontology.py` : point de départ pour l’ontologie, à étendre vers le Soul Graph.
- `src/interpolation.py` : projection 1→9 ou heuristique secondaire.
- `src/ethics.py` : shim de compatibilité déprécié.
- `src/safety.py` : sécurité applicative externe.
- `src/engine.py` : orchestration Soul Snapshot → ReactionState implémentée.
- `src/activation.py` : propagation causale bornée.
- `src/evolution.py` : création explicite de snapshots ultérieurs.

---

## 12. Tests minimum

1. Snapshot immuable après `react()`.
2. Même snapshot + même stimulus + même config → même `ReactionState` en mode déterministe.
3. Une relation `inhibits` réduit effectivement l’activation cible.
4. Un chemin contradictoire peut modifier l’interprétation finale.
5. Les relations purement sémantiques ne propagent pas causalement par défaut.
6. Un trait projeté ne peut pas modifier directement le graphe source.
7. Les assertions hypothétiques peuvent être exclues par configuration.
