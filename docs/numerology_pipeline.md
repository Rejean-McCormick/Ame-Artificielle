# Numerology Pipeline — génération d’hypothèses

## 0. Rôle

Ce pipeline calcule des signatures numérologiques et les transforme en **propositions de dispositions** destinées au Soul Graph.

Il ne produit pas directement une personnalité finale.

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

Les dualités :

```text
9/1, 8/2, 7/3, 6/4, 5 pivot
```

sont conservées comme structure archétypale.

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

---

## 4. Intégration

Les propositions sont converties en assertions distinctes dans le snapshot ou dans un artefact de travail.

Elles doivent conserver :

- méthode de calcul ;
- version ;
- inputs utilisés ;
- statut hypothétique ;
- éventuelle concordance avec des observations.

---

## 5. Tests

- réduction correcte ;
- inversion correcte ;
- stabilité du résultat ;
- couverture 1..9 ;
- aucun mapping silencieux lorsqu’un archétype manque ;
- séparation des propositions symboliques et des observations.
