# Jobs et Gates face à l’ouverture d’une plateforme

La scène fictive part d’une demande d’accès élargi par un partenaire. L’ouverture pose qu’un prototype restreint peut préserver l’interface existante. Les deux fiches s’arrêtent au 29 mai 2007. L’entretien mené par Kara Swisher et Walt Mossberg le 30 mai et publié le 31 mai sert de comparaison documentaire. Ses passages sont extérieurs aux corpus et aux règles de la scène. Les deux branches et leur contrôle ont été exécutés et figés avant que les passages retenus ici soient communiqués à l’auteur de la scène. L’entretien était déjà connu dans ses grandes lignes. [Transcription officielle d’AllThingsD](https://allthingsd.com/20070531/d5-gates-jobs-transcript/)

## Sorties figées

Les deux branches reprennent le même état d’ouverture. Le moteur change le niveau de focus de Gates puis transmet la proposition retenue à Jobs, dont l’état initial est le même dans les deux branches. Les nombres sont des scores internes de classement.

| Focus de Gates | Prototype limité | Essais de compatibilité | Suite chez Jobs |
| --- | ---: | ---: | --- |
| Absent à l’ouverture | 0,485809 | 0,485809 | L’égalité laisse le choix ouvert. |
| Niveau 4 | **0,65584215** | 0,485809 | Envisage un essai délimité avec le partenaire en préservant l’interface. |
| Niveau 1 | 0,485809 | **0,65584215** | Fixe le périmètre des tests autour de l’interface à préserver. |

Dans le contrôle, l’état de Jobs passe à la phase de réponse sans recevoir de proposition. Le moteur renvoie zéro réponse candidate. [Code de la scène](../examples/jobs_gates_platform.py) · [Tests de la scène](../tests/test_jobs_gates_platform.py)

## Comparaison avec l’entretien réel

**Prototype et partenariat.** Vers 30 min 50 s, Gates explique que le matériel et le logiciel peuvent être conçus ensemble au stade du prototype et que les collaborations avec différents fabricants apportent de la variété, notamment pour les téléphones. Vers 54 min 54 s, Jobs décrit le choix de partenaires spécialisés et la responsabilité d’Apple dans la conception d’une expérience cohérente. Cela rejoint l’idée d’une collaboration ciblée. L’offre d’un pilote commun, son périmètre convenu et la réponse conditionnelle de Jobs appartiennent à la scène fictive. [Transcription officielle](https://allthingsd.com/20070531/d5-gates-jobs-transcript/) · [Version horodatée](https://allaboutstevejobs.com/videos/misc/d5_conference_steve_bill_2007)

**Le précédent du Macintosh.** Vers 17 min 04 s, Mossberg évoque l’accès de Microsoft à un prototype du Mac et Jobs confirme. Vers 19 min 03 s, Jobs précise qu’Apple a conçu le Macintosh et a fait appel à Gates et à son équipe pour écrire des applications. Ce récit rétrospectif illustre un accès précoce dans une collaboration entre les deux entreprises. Dans ce cas, l’invitation vient d’Apple. [Transcription officielle](https://allthingsd.com/20070531/d5-gates-jobs-transcript/) · [Version horodatée](https://allaboutstevejobs.com/videos/misc/d5_conference_steve_bill_2007)

**Compatibilité et interface.** Vers 39 min 18 s, Jobs décrit un partage concret des rôles. Google fournit le service de cartographie et l’API, tandis qu’Apple conçoit l’application iPhone. À la suite d’une question du public, vers 1 h 15 min, Gates souligne l’apport des standards Internet et des formats vidéo à la convergence des appareils. L’analogie porte sur l’articulation entre des composants compatibles et une interface conçue par Apple. Le passage sur les standards répond à un membre du public. Le cahier d’essais demandé à Jobs et la limite qu’il lui fixe relèvent de la simulation. [Transcription officielle](https://allthingsd.com/20070531/d5-gates-jobs-transcript/) · [Version horodatée](https://allaboutstevejobs.com/videos/misc/d5_conference_steve_bill_2007)

## Portée

Les mécanismes s’appuient sur des précédents datés. À WinHEC 2006, Microsoft annonce un kit de développement Windows Live pour les partenaires, et Gates évoque la compatibilité des applications et les essais de pilotes lors du passage au 64 bits. Apple annonce en 2005 un kit pour préparer la transition du Mac vers Intel et présente à Macworld en janvier 2007 un appareil et une interface conçus ensemble. L’entretien D5 apporte des exemples connexes et prend sa valeur comme comparaison de positions publiques. [WinHEC 2006, annonces Microsoft](https://news.microsoft.com/source/2006/05/23/microsoft-readies-partners-and-customers-for-next-generation-platforms/) · [Discours de Gates](https://news.microsoft.com/speeches/bill-gates-winhec-2006/) · [Kit de transition d’Apple](https://www.apple.com/newsroom/2005/06/06Apple-to-Use-Intel-Microprocessors-Beginning-in-2006/) · [Présentation de l’iPhone](https://www.apple.com/newsroom/2007/01/09Apple-Reinvents-the-Phone-with-iPhone/)

La concordance est qualitative. La scène montre qu’un changement de focus départage deux propositions définies dans le profil de Gates et que la proposition transmise déclenche la règle correspondante dans le profil de Jobs. L’entretien fournit un rapprochement de contenu. L’identification d’un niveau de focus chez les personnes réelles et la mesure d’une capacité à prédire leur réponse demanderaient des observations et un protocole distincts.

Pour rejouer les branches avec leurs traces complètes, lancer `python -X utf8 -m examples.jobs_gates_platform --json`.
