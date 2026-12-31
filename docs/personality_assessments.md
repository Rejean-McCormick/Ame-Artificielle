# Importer des résultats de tests de personnalité

La passerelle lit les scores déjà calculés dans un fichier JSON. Elle conserve l’instrument, le barème, la date, la référence du rapport et les valeurs d’origine dans le snapshot. Les scores absents restent indéterminés. Plusieurs rapports peuvent être rattachés au même profil. Chaque rapport conserve sa propre échelle.

| Instrument | `scale` | Scores pris en charge |
| --- | --- | --- |
| BFI-2 (60 items) | `mean_1_5` | Moyennes des cinq domaines, de 1 à 5 |
| IPIP-NEO-120 | `raw_sum_1_5` | Sommes de 24 à 120 pour les domaines, de 4 à 20 pour la facette C6 (*Cautiousness*) |
| IPIP-NEO-120 | `percentile_0_100` | Percentiles des domaines et de C6, avec une référence normative `norm_ref` |

Les noms d’entrée communs sont `extraversion`, `agreeableness` et `conscientiousness`. Le BFI-2 emploie aussi `negative_emotionality` et `open_mindedness`. L’IPIP-NEO-120 emploie `neuroticism` et `openness_to_experience`, avec `cautiousness` pour C6. [Article original du BFI-2](https://www.colby.edu/wp-content/uploads/2013/08/Soto_John_2017.pdf) · [Johnson, IPIP-NEO-120](https://doi.org/10.1016/j.jrp.2014.05.003) · [Cotation de l’IPIP](https://ipip.ori.org/newScoringInstructions.htm)

La passerelle ramène chaque résultat sur l’intervalle de 0 à 1 au sein de son propre barème. Une moyenne BFI-2 de 3 sur 5 donne 0,5, le milieu de l’échelle. Un 50e percentile donne aussi 0,5 et représente un rang dans le groupe de référence fourni. La provenance permet de distinguer ces deux mesures. [IPIP, normes et jeux de données](https://ipip.ori.org/newNorms.htm)

## Import simple

Exemple fictif à enregistrer dans `rapport.json`.

```json
{
  "person_id": "person:john-doe",
  "instrument": "ipip-neo-120",
  "assessed_on": "2025-04-30",
  "report_ref": "exemple-fictif-ipip",
  "scale": "raw_sum_1_5",
  "scores": {
    "extraversion": 72,
    "agreeableness": 85,
    "conscientiousness": 91,
    "neuroticism": 60,
    "openness_to_experience": 80,
    "cautiousness": 16
  }
}
```

```bash
python -X utf8 -m examples.import_personality_assessment rapport.json --snapshot examples/data/john-doe-age-35.snapshot.json --output profil-enrichi.json
```

Le rapport apparaît dans `graph.metadata.personality_assessments` du nouveau snapshot, lié au snapshot de départ. L’identifiant de personne doit correspondre et, si le snapshot fixe une date `as_of`, la date du test doit se situer dans cet horizon. Sans `--snapshot`, la commande crée un profil qui contient les mesures et possède un graphe vide. L’API Python est `import_personality_assessment(snapshot, report)`.

## Influence facultative sur le délai

Les scores importés servent de mesures de profil. Pour qu’un score influence le moteur, on fournit une règle explicite pour `deliberation` ou `competition_sensitivity`. L’exemple ci-dessous relie la prudence C6 au rythme de base. Les bornes sont un choix de simulation. Pour une règle basée sur des percentiles, `norm_ref` doit correspondre à celui du rapport.

```json
{
  "instrument": "ipip-neo-120",
  "scale": "raw_sum_1_5",
  "mapping_ref": "exemple-prudence-v1",
  "parameters": {
    "deliberation": {"score": "cautiousness", "at_min": 0.25, "at_max": 0.75}
  }
}
```

```bash
python -X utf8 -m examples.import_personality_assessment rapport.json --snapshot profil-enrichi.json --timing-mapping regle.json --output profil-avec-delai.json
```

En enregistrant la règle dans `regle.json`, le score fictif de prudence de 16 donne une position de 0,75 sur la plage de 4 à 20. La règle fixe `deliberation` à 0,625. Dans la formule du moteur, cela donne un délai de base simulé de 1,15 s, avant l’effet du contexte et des options concurrentes. La trace référence le rapport et la règle employés. Une calibration sur des délais de réponse observés serait nécessaire pour interpréter ce réglage comme une estimation du rythme d’une personne réelle. [Facettes IPIP-NEO-120](https://ipip.ori.org/30FacetNEO-PI-RItems.htm) · [Calcul du délai simulé](engine_spec.md#délai-de-réponse-simulé)
