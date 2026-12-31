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
    "appraisals": list[dict],
    "inner_state": dict,
    "active_paths": list[dict],
    "affective_state": dict,
    "intentions": list[dict],
    "reaction_tendencies": list[dict],
    "integrated_response": dict | None,
    "response_timing": dict | None,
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

Le moteur accepte directement des événements structurés. Un appelant peut fournir le résultat d'un parseur ou déclarer la situation, par exemple avec `{"events": [{"node_id": "event:meeting", "status": "actual", "actor_id": "person:john", "target_id": "person:other"}]}`. Il existe quatre statuts, `actual`, `anticipated`, `remembered` et `negated`. Les participants restent dans la trace de l'événement.

Le champ facultatif `features` contient des observations scalaires associées à cette occurrence, par exemple `{"witnesses_present": true, "threatening_gesture": false}`. Les événements déclarés restent accessibles dans `trace.reported_events`. Une valeur absente est distincte de `false` et de `null`.

Un nœud qui déclare `properties.event_statuses` exige un événement structuré de statut compatible. Un nœud marqué `propagation_only` doit être atteint par une relation du graphe. Le moteur conserve la recherche lexicale pour les autres nœuds. Le texte seul ne résout ni la négation ni le statut d'un événement.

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

Un nœud `Context` peut déclarer un indice ancré sur des faits précis.

```json
{
  "situation_cue": {
    "event_id": "event:meeting",
    "status": "actual",
    "features": {"witnesses_present": true, "threatening_gesture": false}
  }
}
```

L’ancrage exige que toutes les valeurs soient présentes et concordantes sur une même occurrence. La trace indique l’événement et les observations qui ont permis l’activation de l’indice. La comparaison porte sur des observations déclarées par l’appelant.

---

## 5. Étape C — propagation

Algorithme minimal :

```text
activation <- retained entry nodes
repeat until stable or max_steps:
    compute signed inputs from the previous round
    add signed inputs to fixed entry scores
    clamp scores and retain nodes above threshold within capacity
```

Paramètres :

```text
max_steps
activation_threshold
default_decay
max_active_nodes
```

Le seuil global détermine quels nœuds restent actifs. Un seuil d'arête peut remplacer le seuil par défaut d'une contribution. La trace indique si le calcul est arrivé à un état stable, le signal transmis par chaque arête et l'effet qu'aurait son retrait sur le score borné de sa cible au même tour. Cet effet local est calculé avant le seuil et la limite de capacité.

---

## 6. Étape D — intellect et réévaluation

Chaque `InterpretationPattern` actif peut déclarer une appréciation subjective sous `properties.appraisal`, par exemple `{"threat": 1.0, "goal_compatibility": -0.7}`. La sortie `appraisals` expose le nœud, son activation, les racines de la trace, la valeur de chaque dimension et son produit par l’activation. Les coefficients valides sont dans `[-1, 1]`. Les dimensions décrivent le contenu de l’évaluation. Les arêtes utilisent l’activation du nœud pour calculer les effets sur la réaction.

Une relation `triggers_reappraisal_of` issue d'un nœud `IntellectualRule` réduit l'activation de l'interprétation visée. La trace identifie cette mise à jour comme `reappraisal`. Les relations sémantiques `contradicts`, `confirms` et `revised_by` peuvent documenter le graphe. Leur présence seule ne déclenche pas le calcul de réévaluation.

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

### États locaux et attention

Les neuf niveaux de la charte ont chacun une activation, un affect et un degré d'accès à la conscience. Un mécanisme annoté par `processing_layers` contribue aux niveaux indiqués. L'état local peut aussi inclure une tonalité et une activation de fond définies dans le profil. Les états coexistent au même tour et peuvent avoir des valences différentes. [Charte 1→9](interpolation_axis.md)

Le niveau d'ancrage `home_level` et la tonalité de fond appartiennent au graphe du snapshot. Le focus `context.focus_level` appartient au stimulus. Il vaut de 1 à 9 et peut revenir à l'ancrage avec `null`. Sans niveau d'ancrage ni focus déclaré, la réaction est évaluée sans gain attentionnel. Le moteur applique un facteur de `1,35` aux contributions entrantes des croyances, associations, interprétations ou règles intellectuelles associées au niveau focalisé. Il consigne ce facteur dans la trace des arêtes concernées. Le facteur est un paramètre de simulation.

Le rapport `inner_state` contient l'ancrage, le focus, les neuf états locaux et `conscious_levels`. L'accès par défaut d'un niveau est de `0,25`. Un niveau au focus a un accès de `1`. La vue consciente sélectionne les niveaux actifs dont l'accès atteint `0,60`. Les mécanismes des autres niveaux continuent de participer au calcul causal lorsqu'ils s'activent.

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

Un nœud `IntellectualRule` actif annoté `processing_layers: [5]` peut aussi déclarer `integration: {"primary": "approach", "secondary": "avoid", "outcome": "cautious_approach"}`. Si les deux tendances dominantes suivent cet ordre avec des scores strictement décroissants, le moteur produit une `integrated_response` qui conserve les deux scores, leurs nœuds d'appui et la règle utilisée. Les tendances d'origine restent accessibles.

### Délai de réponse simulé

Le délai dépend du rythme du profil, de sa sensibilité à la concurrence entre réponses et de la situation du tour. Tous les paramètres d’entrée sont gradués de 0 à 1.

- `response_profile` dans les métadonnées du graphe renseigne `deliberation` (0,5 par défaut) et `competition_sensitivity` (0,75 par défaut). `engine.build_snapshot(response_profile=…)` permet de les configurer. Un snapshot antérieur utilise les valeurs par défaut.
- `context.response_context` renseigne `complexity` et `urgency` pour le tour. Les deux valent 0 par défaut. Une situation plus complexe rallonge le délai et une urgence plus forte le raccourcit.
- `competition` est le rapport du deuxième score positif sur le premier. Il vaut 0 pour une seule tendance positive et atteint 1 lorsque les deux meilleures sont à égalité. Deux scores presque équivalents produisent un délai presque aussi long qu’une égalité, à profil et contexte identiques.

```text
base_delay_seconds = 0.4 + 1.2 × deliberation
delay_seconds = base_delay_seconds × (1 + complexity) × (1 − 0.5 × urgency)
                × (1 + competition_sensitivity × competition)
```

`response_timing` contient le délai et ses facteurs. À égalité, cette durée représente une délibération et le choix reste en suspens. Sans tendance positive, `response_timing` vaut `null`. Le calcul intervient après le classement. Les secondes sont des unités de simulation et l’appel au moteur retourne immédiatement.

### Rendu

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

### 9.1. Scène évolutive

`engine.start_scene(snapshot=...)` crée un `SceneState` temporaire lié à l'identifiant du snapshot. `engine.advance_scene(snapshot=..., scene=..., stimulus=...)` recalcule la réaction avec les données effectives du nouveau tour. Il retourne un nouvel état. L'appelant gère la durée de la scène et peut repartir du même état pour calculer plusieurs suites. Pour comparer deux états biographiques ou une version du graphe dont une arête a été retirée, amorcer une scène par snapshot et leur soumettre la même suite d'observations.

Chaque événement qui doit persister dans la scène reçoit un `occurrence_id`. Deux rencontres du même type utilisent deux identifiants d'occurrence distincts et peuvent partager un `node_id`. Le premier signalement d'une occurrence fixe son `node_id`. Une mise à jour partielle adressée au même `occurrence_id` peut omettre le `node_id` et le `status` déjà connus. Les observations dans `features` fusionnent clé par clé. Une clé fournie avec `False` ou `None` porte une valeur explicite. Les clés omises conservent leur valeur effective. `.turns` conserve l'historique des changements et `.events` présente l'état courant des occurrences. Les événements transmis sans `occurrence_id`, le texte, les concepts et les acteurs s'appliquent au tour courant. Dans le contexte, le réglage `focus_level` peut être repris au tour suivant.

`.latest` vaut `None` à l'ouverture de la scène, puis donne le dernier tour. `.event_changes` décrit les champs d'événement et les observations modifiés. La valeur `before` est absente pour un champ nouvellement renseigné et peut valoir `None` lorsqu'une observation inconnue était déjà enregistrée. `.appraisal_changes` indique par nœud si une évaluation apparaît, disparaît ou change d'activation depuis le dernier tour. `.reaction` contient la sortie complète de `react()`, y compris son `reaction_state` et sa trace, et `.number` indique le numéro du tour. `.to_dict()` expose une représentation de la scène.

Un changement d'évaluation provient des observations fournies par l'appelant et de leur traitement dans le graphe. L'appelant observe la réponse de l'interlocuteur et transmet les indices structurés comme données du tour. Une branche dans laquelle un fait est corroboré peut ainsi produire une autre évaluation qu'une branche où l'appelant rapporte une observation différente ou encore inconnue. La trace explique ce changement dans le modèle. Une attribution du même mécanisme à une personne réelle demande des observations indépendantes. [API et exemple](code_reference.md#scène-évolutive) · [Dynamique de l'évaluation dans EMA](https://www.sciencedirect.com/science/article/pii/S1389041708000314)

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
