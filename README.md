# Oral Oncology Evidence Lab

Streamlit research prototype for source-based oral/dental oncology evidence retrieval. No API credentials are needed. This version uses a NetworkX property graph, BM25-style lexical retrieval, bounded graph reranking, and deterministic extractive answers. It does **not** yet implement LLM generation or Neo4j persistence.

## Run

Use Python 3.12 or 3.13.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Private deployment

The public repository contains app code only: no corpus, encoded corpus, passwords, or decryption keys. The knowledge base lives entirely in the separately supplied private Streamlit Secrets settings.

1. On Streamlit Community Cloud, choose repository `ric-m-pixel/pediatric-dental-graphrag`, branch `extractive-evidence-v1`, entry point `app.py`, and Python 3.12.
2. Paste the **entire** separately supplied private TOML file into Advanced settings > Secrets (or Settings > Secrets for an existing app). Never commit that file to GitHub.
3. Save and deploy. Enter the file's `APP_PASSWORD` value on the app's login page.
4. The corpus loads automatically on every app restart. No article upload or language-model API key is required.

The settings file is approximately 297 KB. It contains a randomly generated access password and a `[knowledge_base]` section containing the compressed extraction and its SHA-256 integrity checksum. Compression and base64 are not encryption: this file must stay private. The nested section avoids exporting the large corpus as an environment variable. Community Cloud acceptance of these settings must be verified when deployed; this repository's checks validate local Streamlit loading and retrieval.

For local development only, put these settings in the ignored `.streamlit/secrets.toml`. Missing passwords, incorrect passwords and corrupted settings fail closed before evidence is displayed. A password change invalidates existing sessions on their next rerun. Use **Lock session** to clear the current session.

This is shared-password access, not individual user accounts. Anyone given the password can query and download the corpus. Keep the settings file and original extraction backed up privately. After authentication, the optional sidebar JSON upload overrides the corpus for that session. The plaintext fallback `data/guideline_recommendations.json` is for local development and remains ignored. Queries are not written to disk; evidence is cached in server memory. The application makes no clinical or language-model network requests.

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
