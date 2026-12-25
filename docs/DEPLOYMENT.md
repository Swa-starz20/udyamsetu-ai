# Future deployment

Status **DEFERRED**.

The app builds into a non-root FastAPI container with static frontend assets and uses database URLs supplied at runtime. For a separately authorized deployment, confirm current free plans, billing, regional support and cold-start constraints before selecting an application host and PostgreSQL service. Render and Neon are candidates to reassess at that point.

Provide persistent PostgreSQL with pgvector, apply Alembic and initialize LangGraph checkpoints before serving requests. Configure APP_ENV=production with the exact HTTPS APP_ORIGIN, external secrets, network restrictions, provider quotas and backups. Verify preview health, certificate and cookie behavior, app isolation, workflow recovery and costs. This repository does not configure hosting.
