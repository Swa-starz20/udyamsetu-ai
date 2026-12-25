# Evaluation

The test material contains 12 synthetic founder personas and multilingual labeled retrieval queries. No real founder or application was used.

## Observed runs

- 30 backend tests passed against local PostgreSQL with pgvector plus isolated unit cases. Coverage included 9 exact finance fixtures, eligibility and stale records, multilingual retrieval, idempotent ingestion, invalid evidence IDs, prompt screening, CSRF and Origin, expired and revoked sessions, isolation, CSV access and checkpoint resumption with a controlled provider double.
- 2 Vitest frontend API-client tests passed.
- 4 Playwright checks passed in Chrome desktop and mobile emulation. They exercised the profile, finance, schemes, actuals and language paths and reopened intentionally cached snapshots offline. Axe reported zero serious or critical findings on the finance flows tested in those two viewport profiles.
- 22 reviewed records were inserted. Re-ingestion skipped all 22. Live Gemini Embedding 2 produced 22 durable vectors at dimension 768. Genuine hybrid retrieval returned Udyam and successfully reused its public cached query vector after a compatibility fix.
- On the scripted live Marathi journey, Gemini 3.1 Flash-Lite produced a confirmed profile, three opportunities, market validation experiments, a grounded scheme explanation, six artifact types, a roadmap, a tool-backed assistant answer and a confirmed adaptation. The realistic finance fixture yielded ₹4,940 monthly operating profit. The recorded synthetic pilot sale of ₹250 survived adaptation. A provider interruption occurred during the first artifact run and the evaluation resumed the same saved venture.
- The scripted Marathi and Hindi workflows validated 14 structured responses. Including two earlier English extraction probes gave 15 valid responses out of 16 with model output (93.75%). Transport and quota failures produced no structured output. The exploratory aggregate fell below the 95% target. A recorded event showing provider transport success can still fail application schema validation. Keep transport and validation counts separate.
- The live scheme workflow validated evidence IDs. This is a citation integrity check. Manual factual review is limited to the observed sample and the reviewed structured corpus.

The lexical path scored 12/12 Recall@5 (100%) on the small curated benchmark. The live hybrid smoke check demonstrates that real vectors contribute to the eligible-query ranking. These results do not establish general retrieval quality or impact on actual founders.

## Cost and privacy

The owner verified Free tier with billing disabled and authorized synthetic-only live testing. This application reserved a combined maximum of 7 calls/minute and 75/day with 45/day per caller and a 22,000-token minute reservation. Reported quota events reflect conservative application limits or provider throttling. No paid provider feature was used.
