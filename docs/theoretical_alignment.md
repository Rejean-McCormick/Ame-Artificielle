# Alignement théorique et niveaux de preuve

## 1. Portée

Le Soul Graph propose une simulation inspectable de la personnalité en situation. La littérature éclaire le choix des unités, la distinction entre une situation et son interprétation, le déroulement d'une réaction et la variation entre épisodes. Chaque rapprochement motive une décision de conception et indique les observations nécessaires pour l'évaluer.

---

## 2. Modèle d’ingénierie

Le projet pose qu'un graphe sémantique de mécanismes et un moteur d'activation borné peuvent représenter utilement une personnalité. Les tests de cohérence et de reproductibilité portent sur l'exécution. Pour juger de son utilité prédictive, il faut comparer le graphe à un modèle plus simple disposant des mêmes observations et retirer successivement les mécanismes supposés porter cette prédiction. [Protocole de validation](validation_protocol.md)

La propagation d'activation en mémoire sémantique de Collins et Loftus fournit un précédent pour la mise à disposition de concepts associés. Dans le Soul Graph, le type d'arête détermine les opérations exécutées. Une association documente une proximité de sens. Une arête exécutable représente une hypothèse locale du modèle dont l'effet peut être retracé et testé par ablation. Une trace répond à la question « quelle opération a modifié le calcul ? ». L'attribution du mécanisme à une personne demande des données indépendantes. [Collins et Loftus, 1975](https://doi.org/10.1037/0033-295X.82.6.407) · [Spécification du moteur](engine_spec.md)

---

## 3. Modèle psycho-causal

Le graphe représente des relations entre croyances, associations, valeurs, souvenirs, dispositions et mécanismes intellectuels pour approximer certaines différences de réaction. La fidélité recherchée est celle d'un modèle de réactions situées. La conscience phénoménale reste une question philosophique distincte.

### Situations et signatures comportementales

Le modèle CAPS de Mischel et Shoda relie les caractéristiques psychologiques d'une situation à des unités cognitives et affectives. Il prédit que les variations entre situations peuvent suivre un profil stable de type « si… alors… ». Les observations de Shoda, Mischel et Wright en camp de vacances illustrent ce principe par des réactions répétées dans plusieurs types d'interactions. Pour l'évaluer dans EL, il faut comparer plusieurs scénarios par snapshot et couvrir les mêmes catégories de situation dans les épisodes réservés à l'évaluation. Une réaction unique donne un exemple de parcours dans le graphe. [Mischel et Shoda, 1995](https://pubmed.ncbi.nlm.nih.gov/7740090/) · [Shoda, Mischel et Wright, 1994](https://pubmed.ncbi.nlm.nih.gov/7965613/)

Les données d'une scène peuvent indiquer qui agit, ce qui se produit et quels enjeux sont explicitement observables. L'appréciation subjective décrit ce que le sujet en comprend. Une offre d'aide inattendue et une demande insistante peuvent toutes deux mobiliser un souvenir d'entraide, tout en appelant une évaluation différente de l'intention d'autrui. Les événements d'EL portent des informations structurées. L'auteur du graphe déclare les évaluations subjectives sur des nœuds d'interprétation. La trace rattache l'évaluation produite à ce nœud et à ses entrées actives. Les dimensions DIAMONDS illustrent l'intérêt de coder les caractéristiques psychologiques des situations, ainsi que de vérifier l'accord entre évaluateurs. [Rauthmann et coll., 2014](https://pubmed.ncbi.nlm.nih.gov/25133715/) · [Spécification du moteur](engine_spec.md)

### Connaissances, évaluation et régulation

Dans KAPA, Cervone distingue les connaissances durables des évaluations construites en situation. Les croyances, critères d'évaluation et buts peuvent avoir des effets différents. Dans EL, un snapshot fournit ces connaissances et les vecteurs d'évaluation décrivent un épisode. Un même événement peut recevoir deux appréciations associées à deux états biographiques. Les sources des caractéristiques de la scène, celles de l'évaluation et le chemin qui relie l'évaluation calculée à la réaction sont traçables séparément dans l'expérience. Un vecteur éditorial documente une interprétation proposée. Sa fidélité se vérifie sur des appréciations rapportées ou sur des comportements observés indépendamment. [Cervone, 2004](https://pubmed.ncbi.nlm.nih.gov/14756593/)

EMA explicite comment la perception, la mémoire et le raisonnement peuvent renouveler l'évaluation de la relation à une situation. Gross a observé en laboratoire des effets distincts entre la réévaluation et la suppression expressive. Dans EL, le chemin et la trace de réévaluation permettent de tester si une interprétation change avant la tendance de réponse. L'expérience vécue, son expression et sa régulation appellent des observations distinctes. Pour modéliser le renouvellement de l'évaluation au fil d'une interaction, il faudrait représenter des épisodes successifs et les réponses de l'environnement. [Marsella et Gratch, 2009](https://www.sciencedirect.com/science/article/pii/S1389041708000314) · [Gross, 1998](https://pubmed.ncbi.nlm.nih.gov/9457784/)

Une même action peut présenter un bénéfice attendu et un coût redouté. La tâche d'Aupperle et coll. les fait varier dans une même décision. Dans une simulation d'approche prudente, il faut pouvoir examiner les tendances d'approche et d'évitement, puis identifier la règle qui les intègre. Une ablation de l'intégration doit permettre de voir ce qu'apporte la règle aux deux tendances de départ. [Aupperle et coll., 2011](https://pubmed.ncbi.nlm.nih.gov/21843556/)

### Répétition, traits et histoire personnelle

Fleeson observe, dans trois études d'échantillonnage de la vie quotidienne, une forte variabilité intra-individuelle des états associés aux Big Five et une stabilité des tendances centrales sur la période étudiée. La Whole Trait Theory distingue ensuite les distributions qui décrivent les traits des mécanismes qui expliquent les variations observées. Un profil construit en rejouant des scénarios résume les réactions produites par un snapshot sur ce jeu de scénarios. Ses fréquences dépendent de la composition du jeu et de la configuration du moteur. Pour estimer une distribution de comportements humains, il faut échantillonner des épisodes réels et vérifier la comparabilité des situations. [Fleeson, 2001](https://pubmed.ncbi.nlm.nih.gov/11414368/) · [Fleeson et Jayawickreme, 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4472377/)

TESSERA relie la répétition de séquences comprenant situation, attentes, états ou expressions et réactions à des hypothèses de développement à plus long terme. McAdams et Pals distinguent les traits dispositionnels, les adaptations caractéristiques et les récits par lesquels une personne se définit dans un contexte culturel. Les transformations biographiques d'EL permettent de documenter les épisodes et l'interprétation d'un changement, avec une provenance à chaque étape. Ainsi, un ensemble d'expériences répétées avec Bob peut motiver une règle de réévaluation chez le personnage fictif John Doe. La simulation montre les conséquences de cette règle dans le graphe. Le rôle d'événements comparables chez une personne réelle demanderait des observations longitudinales et des explications concurrentes. [Wrzus et Roberts, 2017](https://journals.sagepub.com/doi/10.1177/1088868316652279) · [McAdams et Pals, 2006](https://pubmed.ncbi.nlm.nih.gov/16594837/) · [Snapshots biographiques](snapshots_biographiques.md)

---

## 4. Symboles et prédictions

La numérologie, la carte natale, les correspondances de la charte et les branes ont une fonction interprétative dans le projet. Les formes symboliques de Cassirer donnent un point de comparaison pour penser comment une lecture ordonne l'expérience. Forer montre que des descriptions génériques identiques peuvent sembler personnellement justes. La résonance d'une lecture et sa capacité à prédire une réaction sur un cas inédit réclament donc deux observations différentes. [Cassirer, formes symboliques](https://www.rep.routledge.com/articles/biographical/cassirer-ernst-1874-1945/v-1/sections/philosophy-of-symbolic-forms) · [Forer, 1949](https://doi.org/10.1037/h0059240)

L'idée que des systèmes symboliques différencient des dispositions est une hypothèse empirique. Sous son protocole publié, Carlson obtient un appariement des thèmes natals à des profils psychométriques compatible avec le hasard. Wyman et Vyse observent que des étudiants reconnaissent leurs profils NEO-FFI au-delà du hasard, tandis que la reconnaissance des descriptions natales informatisées reste compatible avec le hasard. Les analyses de Hartmann et coll. sur la saison de naissance et le signe solaire, ainsi que l'étude de Lu et coll. sur les Big Five en Chine, apportent peu de soutien à une prédiction de la personnalité par ces variables. Lu et coll. observent aussi des effets sociaux de l'étiquette astrologique dans certaines expériences. [Carlson, 1985](https://doi.org/10.1038/318419a0) · [Wyman et Vyse, 2008](https://pubmed.ncbi.nlm.nih.gov/18649494/) · [Hartmann et coll., 2006](https://helmuthnyborg.dk/wp-content/uploads/2016/07/Publ_2006_Date-of-birth.pdf) · [Lu et coll., 2020](https://doi.org/10.1037/pspi0000237)

Pour la numérologie, la démonstration de classe de Dlhopolsky porte sur le nombre associé au nom d'usage et sur l'autoévaluation chez onze personnes. Genovese teste le nombre dérivé de la date de naissance chez 806 lauréats du Nobel, avec une distribution compatible avec sa référence uniforme. La prépublication de Yahagi examine des nombres dérivés du nom et de la date en rapport avec des trajectoires publiques. Ses résultats invitent aussi à contrôler la reconnaissance d'identité dans les appariements par modèles de langage. Ces trois études portent sur des calculs ou observables distincts de la règle d'expression inversée d'EL. La recherche d'informations face à un événement ambigu reste une hypothèse à évaluer avec son propre observable et un contrôle sans numérologie. [Dlhopolsky, 1983](https://skepticalinquirer.org/1983/04/a-test-of-numerology/) · [Genovese, 2017](https://www.jasnh.com/pdf/Vol13-No2-article2.pdf) · [Yahagi, prépublication 2026](https://sciety.org/articles/activity/10.31234/osf.io/gm82t_v1) · [Règle pilote](numerology_pipeline.md#règle-pilote-implémentée)

---

## 5. Cadre métaphysique

Le réel peut être pensé comme ordre causal et mathématique, et Dieu comme enchaînement parfait. Cette proposition relève du cadre philosophique. Les vérifications du moteur portent sur les règles du modèle et leurs effets dans la simulation. [Cadre philosophique](philosophical_framework.md)

---

## 6. Règle documentaire

Chaque assertion importante reçoit un statut reconnu dans le projet.

```text
engineering_spec
observed_biographical_claim
psychological_model
hypothesis
symbolic_model
philosophical_claim
experimental_result
```

Dans Kristal, le statut accompagne la source et la portée de l'affirmation. Un écrit daté peut documenter un souvenir rapporté. Le lien entre ce souvenir et une règle de comportement est une interprétation biographique ou une hypothèse selon sa provenance. Le score et le chemin produits en rejouant une configuration constituent le résultat de cette simulation. La prédiction d'un comportement humain appelle une observation indépendante. [Intégration Kristal](kristal_integration.md) · [Validation](validation_protocol.md)
