# Oral Oncology Evidence Lab

Streamlit research prototype for source-based oral/dental oncology evidence retrieval. No API credentials are needed. This version uses a NetworkX property graph, BM25-style lexical retrieval, bounded graph reranking, and deterministic extractive answers. It does **not** yet implement LLM generation or Neo4j persistence.

## Run

Use Python 3.12 or 3.13.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Load `guideline_recommendations.json` using the sidebar. Alternatively place it in `data/guideline_recommendations.json` before running. The full extraction file is intentionally excluded from this public code repository. It contains extensive source quotations and unpublished review annotations. Uploading it to the running app does not commit it to GitHub. It is processed in server memory, so choose app access settings appropriate for your research. No API key or database password is needed.

## Deploy on Streamlit Community Cloud

1. Sign in at https://share.streamlit.io and connect the repository.
2. Select the `extractive-evidence-v1` branch and `app.py` as the entry point.
3. Choose Python 3.12 in Advanced settings and deploy. No secrets are required.
4. Open the deployed URL and load the supplied extraction JSON from the sidebar.

If a private repository is used instead, the corpus can be placed in `data/` to load automatically. Do not publish the corpus in a public repository without deciding its appropriate audience.

## Features

- Query with pediatric-source and extraction-review filters.
- Exact supporting passages, PDF/printed page numbers, population, context, doses, qualifiers and grades.
- Source/condition/context/tension property graph and per-result retrieval traces.
- Separate within-guideline inconsistency findings; no automatic conflict resolution.
- Downloadable query packets, answers, graph and source manifest.
- Graph-on/off switch for a retrieval baseline comparison.
- No web searching, outside clinical knowledge, hard-coded clinical clearance, or patient-specific advice.

## Research limitations

The input extraction is a draft. Review flags are not clinical validation status; absence of a flag does not establish validity. Condition labels are inherited from the extraction and are not independently adjudicated ontologies. Graph edges represent evidence associations, not causation. BM25 scores are not confidence or probability. Alias expansion is lexical only. The abstention threshold is heuristic. The 11 possible within-source tensions must be adjudicated before reporting them as confirmed contradictions. They are corpus findings, not model-performance results.

The UI labels 1,035 extraction records across 17 supplied PDFs; two PDFs are editorials without standalone recommendations. The default pediatric source filter uses S01, S03 and S14; it deliberately does not infer pediatric applicability of other sources. Queries are not persisted. Exports contain query text, filters, source IDs, scores, paths, and a dataset SHA-256 hash.

Future LLM connection should consume only the retrieved evidence packet, preserve qualifiers/populations, return citations at claim level, distinguish uncertainty, and be evaluated against human-adjudicated questions. No language-model provider is called in this version.

## Checks

With the research corpus in `data/`:

```bash
python -m unittest discover -s tests -v
```

Tests cover source integrity, abstention, graph traversal, filters, and linked tensions. They are software checks, not clinical validation.
