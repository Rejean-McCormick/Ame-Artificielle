# Axe 1→9 — état intérieur et foyer d’attention

## 1. But

La charte situe les mécanismes du Soul Graph et décrit les composantes de l’état intérieur qui peuvent être actives au même moment. Les chemins du graphe déterminent comment la situation mobilise ces composantes.

---

## 2. Interprétation

```text
1 -> davantage cognitif / abstrait
...
5 -> intégration / pivot
...
9 -> davantage instinctif / ancré
```

Les repères de la charte gardent leur sens symbolique et fonctionnel dans le modèle.

| Niveau | Repère | Fonction dans la charte |
| --- | --- | --- |
| 1 | Cerveau | Abstraction, raisonnement et conceptualisation |
| 2 | Front | Attention, représentation et anticipation |
| 3 | Gorge haute | Formulation, langage et expression |
| 4 | Poitrine haute | Relation, reconnaissance d’autrui et orientation sociale |
| 5 | Cœur | Intégration affective, attachement et valeur relationnelle |
| 6 | Plexus | Volonté, conflit, affirmation et contrôle |
| 7 | Ventre | Sensation, désir et intuition incarnée |
| 8 | Bassin | Impulsion, énergie d’action et sécurité corporelle |
| 9 | Racine | Instinct, survie et ancrage |

Comme les instruments d’un ensemble, plusieurs niveaux peuvent jouer en même temps. **L’activation** indique combien un niveau est mobilisé. **La tonalité affective** indique la qualité de ce qui s’y exprime. **L’accès conscient** indique dans quelle mesure cette composante est disponible au point de vue du sujet. Un niveau très mobilisé peut peser sur une réaction même quand le sujet remarque surtout une autre composante.

La version historique de la Kréature associe notamment courage et colère au niveau 6, inquiétude et ténacité au niveau 7, sécurité et panique au niveau 9. Ces couples illustrent la variété des tonalités possibles au sein d’un même niveau. Le moteur calcule l’activation et les dimensions affectives à partir du profil et des mécanismes mobilisés dans une situation. Les noms historiques servent à la lecture symbolique de la charte. Source historique dans le dépôt `Omni-Wiki-Rejean-King-Klown`, *Chakras 1→9 — la Colonne de la Kréature*, `KK-fr/anatomie/ame/chakras-1-9.md`.

---

## 3. Annotation du graphe

Le moteur lit `processing_layers` dans les propriétés d’un nœud.

```text
processing_layers = [1, 2]
```

L’annotation accepte plusieurs niveaux lorsqu’un mécanisme contribue à plusieurs composantes. Les nœuds actifs et leurs évaluations restent accessibles dans la trace.

---

## 4. Ancrage habituel et foyer momentané

L’ancrage habituel `home_level` est renseigné dans le snapshot. Le foyer `focus_level` indique le niveau sur lequel le sujet porte son attention dans une situation. L’auteur de la simulation peut attribuer un ancrage au personnage et préciser l’activation de fond, la disponibilité et la tonalité de certains niveaux.

```python
inner_profile = {
    "home_level": 9,
    "levels": {
        "5": {
            "baseline_activation": 0.18,
            "awareness": 0.25,
            "affect": {"valence": 0.4},
        },
    },
}
```

`engine.build_snapshot(..., inner_profile=inner_profile)` enregistre cette configuration. Dans le stimulus, `context={"focus_level": 5}` place le foyer au niveau 5. Le foyer doit être un entier de 1 à 9.

Pour un appel isolé à `react()`, un foyer omis ou `None` ramène à l’ancrage habituel. Dans une scène, omettre `focus_level` reconduit le foyer du tour précédent. Transmettre `None` rétablit l’ancrage du snapshot pour ce tour et les suivants sans nouvelle indication de foyer. Si le sujet n’a ni ancrage renseigné ni foyer explicite, le foyer est indéterminé et le calcul utilise les pondérations ordinaires.

Le foyer rend un niveau plus accessible au point de vue du personnage. Le moteur l’utilise aussi pour pondérer l’apport causal aux mécanismes cognitifs annotés pour ce niveau. Les autres composantes peuvent contribuer à la réaction par leurs propres chemins. Les observations transmises par l’appelant restent consultables dans la trace. [Scène évolutive et API du moteur](engine_spec.md)

### Lecture des neuf niveaux

`reaction_state.inner_state` décrit l’ancrage, le foyer et les états des neuf niveaux. Chaque ligne fournit le repère corporel `region`, l’activation, la disponibilité, les dimensions affectives et les éléments actifs du graphe qui y contribuent. `conscious_levels` indique les niveaux actifs que le modèle rend accessibles au sujet. La trace complète permet d’examiner les autres contributions. Les coefficients de disponibilité, les valeurs affectives et le plan de la charte sont des conventions de la simulation qui appellent une validation propre si on veut les comparer à l’expérience d’une personne.

---

## 5. Interpolation legacy

L’interpolation linéaire historique entre 1 et 9 peut être conservée pour :

- compatibilité ;
- visualisation ;
- prototypes simples ;
- baselines.

Elle ne doit plus être présentée comme une explication suffisante des émotions ou de la personnalité.

---

## 6. Numérologie vs axe

- `digit_archetype` : couche symbolique/numérologique.
- `processing_layers` ou projection 1→9 : couche topologique.

Ils peuvent partager la même échelle numérique sans partager la même signification.
