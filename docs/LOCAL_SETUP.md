# Local setup

Use Python 3.12, Node 24, npm, and a running Docker Desktop Linux engine with Compose. Run commands from the repository root.

```powershell
python scripts/init_env.py
docker compose up -d db
```

The initializer preserves an existing .env. Keep this file local. Use the generated DEMO_ACCESS_CODE to register a pseudonymous synthetic account.

Gemini is disabled by default. In [Google AI Studio](https://aistudio.google.com/rate-limit), confirm access to the configured generation and embedding models, the project's Free usage tier with billing disabled, and current RPM, TPM and RPD. Set conservative application limits below project caps, and add the key only to the local .env. Set GEMINI_FREE_TIER_CONFIRMED=true only after checking these details. Google Free tier can use inputs and outputs to improve its products. Use synthetic, non-confidential business inputs. See [Gemini API terms](https://aistudio.google.com/docs/terms).

Use `docker compose stop` for normal shutdown. The database volume is retained.
