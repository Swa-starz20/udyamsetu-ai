# Decisions

- Same-origin local release using Vite production assets served by FastAPI and a loopback-only exposed port.
- One PostgreSQL instance for SQLAlchemy application tables, pgvector evidence and LangGraph checkpoints. Use Alembic and explicit ingestion commands.
- Deterministic Decimal calculations and typed, evidence-cited eligibility rules. Use reciprocal rank fusion for public lexical and semantic evidence and expose lexical degradation.
- Bounded AI workflows with PostgreSQL checkpoints and explicit confirmation for consequential modifications.
- Application shell caching and explicit, read-only offline snapshots. Private API responses are never precached.
- Cloud deployment is DEFERRED.

Public provider documentation consulted on 2026-12-25. [Gemini pricing](https://aistudio.google.com/docs/pricing), [project rate limits](https://aistudio.google.com/docs/rate-limits), [embedding API](https://aistudio.google.com/docs/embeddings), [Gemini terms](https://aistudio.google.com/docs/terms). Account-specific access and limits remain pending. Only synthetic public-safe business inputs can be used for this prototype's Free-tier requests.
