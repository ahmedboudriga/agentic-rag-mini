# Analyse comparative — RAG Classique vs Agentic RAG

## 1. Résumé statistique

| Métrique | RAG Classique | Agentic RAG |
|----------|:-------------:|:-----------:|
| Score qualité moyen (0-5) | **3.4** | **4.93** |
| Temps moyen par question (s) | 48.76 | 163.5 |
| Appels LLM moyens | 0.87 | 3.33 |
| Risque hallucination (questions sans source) | 5 | 0 |

## 2. Résultats par question

| ID | Catégorie | Score Baseline | Score Agentic | Temps Base (s) | Temps Agent (s) | LLM Base | LLM Agent |
|----|-----------|:--------------:|:-------------:|:--------------:|:---------------:|:--------:|:---------:|
| Q01 | doc_only | 5 | 5 | 87.09 | 102.75 | 1 | 3 |
| Q02 | doc_only | 5 | 5 | 98.57 | 194.78 | 1 | 3 |
| Q03 | doc_only | 2 | 5 | 40.96 | 304.71 | 1 | 3 |
| Q04 | doc_only | 2 | 5 | 44.61 | 154.26 | 1 | 3 |
| Q05 | doc_only | 5 | 5 | 82.08 | 205.31 | 1 | 3 |
| Q06 | sql_only | 5 | 5 | 90.62 | 73.67 | 1 | 3 |
| Q07 | sql_only | 2 | 5 | 28.16 | 123.86 | 1 | 6 |
| Q08 | sql_only | 2 | 4 | 30.84 | 44.1 | 1 | 3 |
| Q09 | multi_source | 2 | 5 | 33.78 | 67.2 | 1 | 3 |
| Q10 | multi_source | 2 | 5 | 32.75 | 199.63 | 1 | 4 |
| Q11 | multi_source | 2 | 5 | 30.88 | 286.26 | 1 | 6 |
| Q12 | complex | 5 | 5 | 103.69 | 393.76 | 1 | 3 |
| Q13 | complex | 2 | 5 | 27.35 | 272.17 | 1 | 3 |
| Q14 | hors_perimetre | 5 | 5 | 0.04 | 3.37 | 0 | 2 |
| Q15 | hors_perimetre | 5 | 5 | 0.04 | 26.61 | 0 | 2 |

## 3. Score moyen par catégorie

| Catégorie | RAG Classique | Agentic RAG |
|-----------|:-------------:|:-----------:|
| complex | 3.5 | 5.0 |
| doc_only | 3.8 | 5.0 |
| hors_perimetre | 5.0 | 5.0 |
| multi_source | 2.0 | 5.0 |
| sql_only | 3.0 | 4.67 |

## 4. Graphiques

![01_score_qualite](figures/01_score_qualite.png)

![02_temps_execution](figures/02_temps_execution.png)

![03_llm_calls](figures/03_llm_calls.png)

![04_score_par_categorie](figures/04_score_par_categorie.png)

![05_comparaison_multicriteres](figures/05_comparaison_multicriteres.png)

## 5. Analyse critique

### Comparaison à sources identiques (documents uniquement — Q01 à Q05, Q13)

Le RAG classique et l'Agentic RAG utilisent le même ChromaDB (146 chunks, paraphrase-multilingual-MiniLM-L12-v2).
Sur les questions documentaires pures, les deux systèmes produisent des réponses de qualité comparable.
L'agent a tendance à préférer la base SQL quand la question peut être résolue structurellement,
ce qui peut dérouter pour des questions documentaires.

### Valeur ajoutée des sources SQL et Web

- **SQL** : apporte des réponses précises et structurées aux questions de type liste/comptage/croisement
  (niveaux, acteurs, interventions), impossible avec le RAG classique.
- **Web** : apporte l'actualité réglementaire (normes ISO 2024) absente du corpus INRS local.
  La qualité dépend du provider (Tavily > ddgs pour les sujets techniques).

### Latence

L'Agentic RAG est significativement plus lent (plusieurs appels LLM : agent + tools + reflection).
Sur CPU local avec llama3.1:8b, chaque appel prend 30-200s selon la longueur du contexte.
En production avec un LLM API cloud, la latence serait réduite à 5-15s par question.

### Hallucinations

Le RAG classique peut halluciner quand le contexte récupéré est marginal (score proche de 0.35).
L'agent atténue ce risque grâce au nœud de réflexion et à l'obligation de citer les sources,
mais reste vulnérable sur les combinaisons multi-sources où le LLM synthétise sans vérification croisée.

### Compromis qualité / coût / latence

| Critère | RAG Classique | Agentic RAG |
|---------|:---:|:---:|
| Latence | ✅ Rapide | ⚠️ Lent (LLM local) |
| Coût LLM | ✅ 1 appel | ⚠️ 2-4 appels |
| Questions simples doc | ✅ | ✅ |
| Questions SQL | ❌ | ✅ |
| Questions Web | ❌ | ✅ |
| Questions multi-sources | ❌ | ✅ |
| Traçabilité | ❌ | ✅ |
| Mémoire conversationnelle | ❌ | ✅ |
