# Architecture

The system is split into a React frontend and a FastAPI backend.

```mermaid
flowchart LR
    CSV[CSV upload] --> API[FastAPI]
    API --> PIPE[Analysis pipeline]
    PIPE --> N[Normalization]
    N --> D[Duplicate detection]
    N --> O[Order extraction]
    N --> C[Rule-based classification]
    N --> SLA[Business-hours SLA]
    D --> R[Analysis response]
    O --> R
    C --> R
    SLA --> R
    R --> UI[React dashboard]
    UI -->|User requests draft| DR[Draft endpoint]
    DR --> LLM[Optional LLM provider]
    LLM --> V[Output validation]
    V --> UI
```

## Request flow

1. The frontend uploads a CSV to the analysis endpoint.
2. The backend validates and normalizes rows.
3. Independent analysis stages identify duplicates, order references, categories, and SLA state.
4. The dashboard renders aggregate metrics, message details, and the attention queue.
5. The browser refreshes countdown values without repeatedly invoking the LLM.
6. Reply drafting is a separate, explicit action. The backend validates the returned text before making it available for human editing.

## Runtime boundaries

- Nginx serves the frontend production bundle.
- Nginx forwards `/api/` requests to the backend service.
- The backend mounts `data/` for CLI input/output.
- LLM credentials are supplied through environment variables and must not be committed.
