# Traits Schema — projection dérivée

## 1. Rôle

Les traits restent utiles, mais ils ne constituent plus le modèle fondamental de la personnalité.

```text
Soul Graph -> Trait Projection -> TraitVector
```

Le `TraitVector` sert à :

- comparer des sujets ;
- faire du matching ;
- afficher une interface ;
- calculer des distances ;
- créer des baselines expérimentales ;
- résumer rapidement un snapshot.

---

## 2. Trait

```json
{
  "trait_id": "openness",
  "label": "Ouverture",
  "definition": "...",
  "scale": [-1, 1],
  "projection_version": "1.0"
}
```

---

## 3. Projection

Un score est calculé à partir de motifs du graphe.

Exemple conceptuel :

```text
openness =
  + weight(curiosity dispositions)
  + weight(novelty-seeking relations)
  + weight(tolerance-of-ambiguity rules)
  - weight(rigidity patterns)
```

La formule doit être versionnée et testable.

---

## 4. Set minimal recommandé

### Cognition
- curiosity
- analysis
- abstraction
- focus
- flexibility

### Affect
- emotional_stability
- threat_sensitivity
- attachment_intensity
- empathy
- compassion

### Social
- cooperation
- assertiveness
- social_openness
- dominance
- trust_propensity

### Volition
- discipline
- order
- risk_taking
- adaptability
- responsibility

### Sens / valeurs
- meaning_seeking
- transcendence
- altruism
- autonomy

Les émotions instantanées comme `joy`, `anger` ou `fear` devraient généralement être sorties du TraitVector et traitées comme états transitoires, sauf lorsqu’on mesure explicitement une **disposition** à ces états.

---

## 5. Numérologie

Un digit numérologique ne mappe plus directement vers le TraitVector comme vérité de personnalité.

Il peut fournir des **priors hypothétiques** qui participent à une projection expérimentale séparée.

Il faut donc distinguer :

```text
observed_trait_projection
symbolic_prior_projection
combined_experimental_projection
```

---

## 6. Compatibilité

Les fonctions et fichiers existants qui attendent un TraitVector peuvent continuer à l’utiliser pendant la migration. Ils doivent cependant considérer ce vecteur comme une **vue dérivée d’un snapshot**.
