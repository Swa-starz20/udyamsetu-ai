# Government knowledge base

The starter corpus contains 22 separate government schemes, agency programmes or resources reviewed against the linked sources on 25 December 2026. The structured evidence fields are short paraphrases. Verification covers the recorded claims, and availability is tracked separately from programme status. Older PMEGP information, CMEGP intake and PMFME intake are marked unknown. The recorded SISFS startup deadline passed on 31 May 2026. Stand-Up India is marked closed for the reviewed scheme cycle. Supporting application documents are shown only when verified. Formal eligibility assessment remains with the administering institution or lender.

Run from backend with the project environment active:

```powershell
python -m app.knowledge_cli validate
python -m app.knowledge_cli preview
python -m app.knowledge_cli publish
python -m app.knowledge_cli embed
python -m app.knowledge_cli audit
```

Changes are drafted in the versioned dataset and require review. Increase a record’s version after changing its content. Preview reports proposed writes; publish applies approved entries only. The database stores content hashes, source references, eligibility rules and evidence chunks. Embedding can resume after reaching an application cap, and existing model-matched vectors are preserved. Audit reports effective availability; direct link checks still require manual review.

Keyword scoring uses PostgreSQL full-text search, including normalized Devanagari aliases. Exact cosine ranking is limited to vectors from the configured embedding model. Ranking uses reciprocal rank fusion with one result per scheme. The search form automatically offers hybrid retrieval for curated aliases that are safe to send to the Free-tier provider. Other user search text stays local.
