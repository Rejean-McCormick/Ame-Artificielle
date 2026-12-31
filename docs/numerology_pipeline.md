# Numerology Pipeline — génération d’hypothèses

## 0. Rôle

Ce pipeline transforme des signatures numérologiques en **propositions de dispositions** destinées au Soul Graph. Le calcul de la signature et le choix d'une disposition à proposer sont deux opérations distinctes.

`expression` est calculé à partir des lettres du nom fourni, selon la convention dite pythagoricienne. `life_path` est calculé à partir des chiffres de la date de naissance. Les analyses doivent indiquer la forme retenue pour le nom, la normalisation, la translittération éventuelle, le calendrier et le traitement des nombres maîtres. Les travaux historiques sur le pythagorisme documentent une pensée antique du nombre et invitent à la prudence lorsqu'on attribue des procédures modernes à Pythagore. [Pythagoreanism](https://plato.stanford.edu/entries/pythagoreanism/) · [Genovese, 2017](https://www.jasnh.com/pdf/Vol13-No2-article2.pdf)

---

## 1. Étapes

```text
inputs
 -> calcul pythagoricien
 -> réduction
 -> inversion optionnelle
 -> archétype
 -> règles de mapping versionnées
 -> hypothèses de dispositions
```

---

## 2. Inversion

```text
inv(0) = 0
inv(d) = 10 - d, d dans 1..9
```

Les dualités suivantes forment la structure archétypale.

```text
9/1, 8/2, 7/3, 6/4, 5 pivot
```

L'inversion est réversible sur `1..9`. Le 3 standard et le 7 inversé sélectionnent exactement les mêmes signatures. Appliquer la même règle au chiffre écrit `7` dans chaque encodage teste deux correspondances distinctes.

---

## 3. Sortie recommandée

```json
{
  "signature": {
    "reduced": [7],
    "inverted": [3]
  },
  "model": "inverted_pythagorean",
  "model_version": "1.0",
  "proposals": [
    {
      "node_type": "Disposition",
      "label": "introspection",
      "proposed_strength": 0.6,
      "origin": "hypothesized_innate",
      "status": "hypothesis"
    }
  ]
}
```

Les valeurs numériques sont des paramètres de modèle, pas des mesures psychologiques établies.

### Règle pilote implémentée

`apply_numerology_hypothesis()` propose la règle `numerology.expression-7.seek-information` v1 à partir d'une signature calculée par `build_signature()`. Elle s'applique au nombre d'expression réduit à 3 puis inversé à 7. Sur un événement ambigu déclaré réel, elle ajoute un chemin vers une tendance `seek_information` déjà définie dans le graphe. La force du lien vaut `0,25` et la certitude est enregistrée comme spéculative.

L'observable proposé est la proportion de situations ambiguës inédites où la première réponse demande une précision. Le gain minimal proposé est de cinq points de pourcentage face à un contrôle comparable. Une borne supérieure unilatérale à 95 % sous ce seuil écarterait ce gain minimal. Les scores internes de la démo servent à vérifier le câblage de la règle.

Le test du nombre de naissance chez des lauréats du Nobel porte sur un autre calcul et un autre observable. La prépublication de Yahagi inclut des calculs dérivés du nom, mais porte sur des trajectoires publiques et documente aussi un risque de reconnaissance d'identité. Pour la règle pilote, l'appariement des groupes et les témoins permutés doivent tenir compte des contextes associés au choix des noms et aux dates de naissance. [Genovese, 2017](https://www.jasnh.com/pdf/Vol13-No2-article2.pdf) · [Yahagi, prépublication 2026](https://sciety.org/articles/activity/10.31234/osf.io/gm82t_v1) · [Fryer et Levitt, 2004](https://pricetheory.uchicago.edu/levitt/Papers/FryerLevitt2004.pdf) · [Buckles et Hungerman, 2013](https://www.nber.org/papers/w14573) · [Protocole de validation](validation_protocol.md)

---

## 4. Intégration

Les propositions sont converties en assertions distinctes dans le snapshot ou dans un artefact de travail.

Elles doivent conserver :

- méthode de calcul ;
- version ;
- inputs utilisés ;
- statut hypothétique ;
- éventuelle concordance avec des observations.

Pour comparer les signatures, partir d'un même snapshot de base. `EngineConfig(include_hypothesized=False)` retire l'effet causal des nœuds et arêtes hypothétiques lors d'un appel. Pour obtenir la projection de traits correspondante, utiliser aussi `project_trait_vector(snapshot, include_hypothesized=False)`.

---

## 5. Tests

- réduction correcte ;
- inversion correcte ;
- stabilité du résultat ;
- couverture 1..9 ;
- aucun mapping silencieux lorsqu’un archétype manque ;
- séparation des propositions symboliques et des observations.
