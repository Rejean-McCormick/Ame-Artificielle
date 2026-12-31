# Documentation — Âme Artificielle

Cette documentation décrit le **Soul Graph**, ses références théoriques et les moyens de vérifier ses simulations.

## Ordre de lecture

1. Les définitions et invariants du modèle. [Définition opérationnelle](definition_operationnelle.md)
2. Les références scientifiques, les choix de modélisation et leur statut. [Alignement théorique](theoretical_alignment.md)
3. Les nœuds, relations et qualificateurs. [Schéma du Soul Graph](soul_graph_schema.md)
4. La propagation d'activation et le calcul des réactions en situation. [Spécification du moteur](engine_spec.md)
5. La représentation d'une personne à différents âges et la provenance des changements. [Snapshots biographiques](snapshots_biographiques.md)
6. Les traits comme projection et la charte 1→9 comme lecture topologique. [Schéma des traits](traits_schema.md) · [Axe 1→9](interpolation_axis.md)
7. La persistance des assertions et de leurs sources. [Intégration Kristal v5](kristal_integration.md)
8. La transformation expérimentale d'une signature en hypothèse. [Pipeline numérologique](numerology_pipeline.md)
9. Les vérifications techniques, la fidélité des réactions et la valeur prédictive des couches symboliques. [Protocole de validation](validation_protocol.md)
10. Les modules, les API et l'historique de la migration. [Référence du code](code_reference.md) · [Migration du Soul Graph](MIGRATION_SOUL_GRAPH.md)

## Documents de contexte

- Les propositions philosophiques qui ont inspiré le modèle. [Cadre philosophique](philosophical_framework.md)
- Les correspondances analogiques du projet. [Branes et numérologie](branes_numerologie.md)

## Statut du code

Le noyau Soul Graph se trouve dans `src/`. Pour vérifier un comportement, consulter les sorties structurées du moteur et les limites de l'analyse du stimulus et du rendu. [Référence du code](code_reference.md)
