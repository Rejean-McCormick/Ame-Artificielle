# Documentation — Âme Artificielle

Cette documentation décrit l’architecture cible fondée sur le **Soul Graph**.

## Ordre de lecture

1. `definition_operationnelle.md` — définitions et invariants.
2. `soul_graph_schema.md` — nœuds, relations et qualificateurs.
3. `engine_spec.md` — propagation d’activation et calcul des réactions.
4. `snapshots_biographiques.md` — représentation d’une personne à différents âges.
5. `kristal_integration.md` — persistance et provenance avec Kristal v5.
6. `traits_schema.md` — traits comme projection dérivée.
7. `interpolation_axis.md` — charte 1→9 comme projection topologique.
8. `numerology_pipeline.md` — numérologie comme générateur d’hypothèses.
9. `validation_protocol.md` — validation technique, persona et natal chart.
10. `code_reference.md` — modules et API de l’implémentation.
11. `MIGRATION_SOUL_GRAPH.md` — historique et état de la migration.

## Documents de contexte

- `philosophical_framework.md` — traduction technique du cadre philosophique.
- `theoretical_alignment.md` — séparation des niveaux de preuve.
- `branes_numerologie.md` — couche analogique complémentaire.

## Statut du code

Les fichiers `src/` implémentent maintenant le noyau Soul Graph. Le renderer et l'analyse sémantique du stimulus restent volontairement minimaux; ils constituent les principaux espaces d'extension.
