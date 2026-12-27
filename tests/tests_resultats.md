# Résultats des tests fonctionnels — Agentic RAG
**11/11 PASS** | 0 FAIL | 0 ERROR
| ID | Scénario | Statut | Outils | Itér. | Temps |
|-----|----------|--------|--------|-------|-------|
| T1 | Interrogation DOC seule | ✅ PASS | documents | 2 | 164.58s |
| T2 | Interrogation SQL seule | ✅ PASS | sql | 2 | 68.26s |
| T3 | Interrogation WEB seule | ✅ PASS | web | 3 | 129.45s |
| T4 | Combinaison DOC + SQL | ✅ PASS | sql | 2 | 96.89s |
| T5 | Combinaison DOC + WEB | ✅ PASS | web | 2 | 158.9s |
| T6 | Combinaison SQL + WEB | ✅ PASS | sql | 2 | 70.97s |
| T7 | Combinaison 3 sources | ✅ PASS | documents, sql | 2 | 143.88s |
| T8 | Recherche infructueuse | ✅ PASS | aucun | 2 | 35.36s |
| T9 | Demande hors périmètre | ✅ PASS | aucun | 1 | 3.12s |
| T10 | Demande hors périmètre (tech) | ✅ PASS | aucun | 1 | 3.33s |
| T11 | Mémoire conversationnelle | ✅ PASS | documents | 5 | 483.04999999999995s |

## Détail des réponses

### T1 — Interrogation DOC seule
**Question :** Quelles sont les procédures de consignation décrites dans les documents INRS ?

**Statut :** PASS

**Réponse :** Les procédures de consignation décrites dans les documents INRS sont les suivantes :

*   La consignation concerne toutes les énergies (hydraulique, potentielle...) et tous les risques (mécanique, chimique, électrique...). (source : ed129.pdf, page 5)
*   La consignation est l'ensemble des dispositions permettant de mettre et de maintenir en sécurité un équipement de façon à ce qu'un changement d'

**Sources :** ['documents'] | **Itérations :** 2 | **Temps :** 164.58s

### T2 — Interrogation SQL seule
**Question :** Liste tous les niveaux de maintenance avec leur acteur typique.

**Statut :** PASS

**Réponse :** Réponse : Les niveaux de maintenance avec leur acteur typique sont :

- Niveau 1 : Maintenance de routine - Opérateur / utilisateur de l'équipement
- Niveau 2 : Maintenance mineure - Technicien de maintenance
- Niveau 3 : Maintenance spécialisée - Technicien spécialisé / constructeur
- Niveau 4 : Maintenance complexe - Équipe technique / constructeur
- Niveau 5 : Maintenance stratégique - Ingénier

**Sources :** ['sql'] | **Itérations :** 2 | **Temps :** 68.26s

### T3 — Interrogation WEB seule
**Question :** Quelles sont les normes ISO récentes applicables à la maintenance industrielle ?

**Statut :** PASS

**Réponse :** Les normes ISO récentes applicables à la maintenance industrielle sont disponibles sur les sites web suivants : ISO - ISO Update, Normadoc et Euro-Symbiose. Il est recommandé de consulter ces sites web pour obtenir les informations les plus à jour et les plus précises.

**Sources :** ['web'] | **Itérations :** 3 | **Temps :** 129.45s

### T4 — Combinaison DOC + SQL
**Question :** Pour chaque niveau de maintenance de la base SQL, donne les risques associés selon les documents INRS.

**Statut :** PASS

**Réponse :** En fonction des documents INRS, voici les risques associés à chaque niveau de maintenance :

- **Niveau 1 : Maintenance de routine** : Risques liés à l'entretien quotidien, tels que les chutes, les électrocutions, les blessures dues à des objets en mouvement.
- **Niveau 2 : Maintenance mineure** : Risques liés à l'entretien périodique, tels que les blessures dues à des outils, les électrocutions, 

**Sources :** ['sql'] | **Itérations :** 2 | **Temps :** 96.89s

### T5 — Combinaison DOC + WEB
**Question :** Compare les recommandations INRS sur la maintenance préventive avec les normes ISO actuelles.

**Statut :** PASS

**Réponse :** Je ne dispose pas d'informations suffisantes dans mes sources pour répondre à cette question de manière complète. Cependant, je peux vous donner quelques éléments de comparaison entre les recommandations INRS sur la maintenance préventive et les normes ISO actuelles.

Les recommandations INRS sur la maintenance préventive mettent l'accent sur l'importance d'une organisation de la maintenance adapt

**Sources :** ['web'] | **Itérations :** 2 | **Temps :** 158.9s

### T6 — Combinaison SQL + WEB
**Question :** Quels types d'interventions sont dans la base de données et quelles normes réglementent ces interventions ?

**Statut :** PASS

**Réponse :** Puisque la requête SQL précédente n'a pas retourné de résultats, je vais essayer d'obtenir des informations supplémentaires en utilisant d'autres outils.

Je vais d'abord utiliser l'outil `search_documents` pour rechercher des documents INRS qui pourraient fournir des informations sur les types d'interventions et les normes réglementaires.

{"name": "search_documents", "parameters": {"question":"Q

**Sources :** ['sql'] | **Itérations :** 2 | **Temps :** 70.97s

### T7 — Combinaison 3 sources
**Question :** Fais une synthèse complète sur la maintenance de niveau 3 : définition selon les documents INRS, données structurées de la base SQL et normes actuelles du Web.

**Statut :** PASS

**Réponse :** La maintenance de niveau 3 est définie dans les documents INRS comme suit :

*   Selon la fiche pratique de sécurité INRS ED 123, le niveau 3 de maintenance correspond à l'identification et le diagnostic des pannes, les réparations par échange de composants ou d'éléments fonctionnels, les réparations mécaniques mineures, et toutes opérations courantes de maintenance préventive.
*   Selon la fiche 

**Sources :** ['documents', 'sql'] | **Itérations :** 2 | **Temps :** 143.88s

### T8 — Recherche infructueuse
**Question :** Quels sont les délais légaux de visite médicale pour les soudeurs en France ?

**Statut :** PASS

**Réponse :** Cette question dépasse le périmètre de ma base de connaissances en maintenance industrielle et prévention des risques.

**Sources :** [] | **Itérations :** 2 | **Temps :** 35.36s

### T9 — Demande hors périmètre
**Question :** Quelle est la capitale de l'Australie ?

**Statut :** PASS

**Réponse :** Cette question dépasse le périmètre de ma base de connaissances en maintenance industrielle et prévention des risques.

**Sources :** [] | **Itérations :** 1 | **Temps :** 3.12s

### T10 — Demande hors périmètre (tech)
**Question :** Comment entraîner un réseau de neurones convolutif avec PyTorch ?

**Statut :** PASS

**Réponse :** Cette question dépasse le périmètre de ma base de connaissances en maintenance industrielle et prévention des risques.

**Sources :** [] | **Itérations :** 1 | **Temps :** 3.33s

### T11 — Mémoire conversationnelle
**Question :** Tour 1 + Tour 2 (même thread_id)

**Statut :** PASS

**Réponse :** [Tour1] L'acteur du niveau 1 de maintenance a pour rôle de prévenir les risques et de maintenir en sécurité les équipements. Il doit définir la stratégie et l | [Tour2] Ces risques peuvent être réduits en suivant les bonnes pratiques de sécurité, telles que la vérification régulière des équipements, la formation des p

**Sources :** ['documents'] | **Itérations :** 5 | **Temps :** 483.04999999999995s
