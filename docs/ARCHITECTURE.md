# Architecture

FastAPI serves the Vite-built React application and /api/v1 on one loopback origin. React Router handles workspace pages. TanStack Query maintains authorized views. Tailwind, Radix primitives and a small local component layer provide UI controls. Recharts renders the Decimal engine’s server-calculated cash forecast. The UI uses a core English, Hindi and Marathi translation dictionary.

```mermaid
flowchart LR
    Browser["React workspace and offline snapshot viewer"] --> API["FastAPI REST API"]
    API --> Domain["Founder, venture, finance, market, schemes, studio and execution"]
    API --> Graph["Typed LangGraph workflows and approval interrupts"]
    Domain --> PG["Local PostgreSQL and pgvector"]
    Graph --> PG
    Graph --> Gemini["Gemini API, synthetic inputs"]
    Domain --> Gemini
    Browser --> Local["Service worker shell and IndexedDB snapshots"]
```

Every venture-scoped endpoint checks session ownership. Profiles and first-time roadmap proposals commit only after their respective confirmation flows. The adaptive graph pauses at an approval node and stores state through the PostgreSQL checkpointer. Confirmed adaptation appends a new roadmap while keeping previous tasks and transactions.

Financial scenarios use Decimal and explicit assumptions. The service appends saved financial figures to plans and funding drafts. Scheme metadata and tri-state rules originate in reviewed structured records, and the citation validator accepts only evidence IDs found in the query context. Application availability is evaluated separately from programme status.

Public evidence chunks use a normalized keyword index expression and exact cosine similarity, fused by reciprocal rank. One PostgreSQL instance handles domain records and checkpoints. An opaque random session cookie selects a server-side session. State-changes require an allowed Origin and an independent CSRF value tied to the session.

The application shell is cached separately from APIs. Explicitly saved data is stored under the owning account’s ID. It should be deleted on shared devices.
