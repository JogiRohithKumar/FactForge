# FactForge

**Evidence-based claim verification and misinformation investigation platform**

FactForge helps researchers, fact-checkers and readers investigate factual claims in articles, documents and online content. It extracts checkable statements, retrieves relevant external evidence, evaluates whether that evidence supports or contradicts each claim, and presents traceable citations for human review.

Rather than classifying an entire article as real or fake based on writing style, FactForge treats verification as an evidence retrieval and reasoning problem.

## Problem statement

Online information often combines accurate facts, unsupported assertions, outdated statistics and misleading context. A binary classification alone cannot explain which statement is questionable, what evidence was consulted or why a conclusion was reached.

FactForge addresses this by connecting individual claims to retrieved source passages, preserving their provenance, identifying inconsistencies and allowing investigators to review and export their findings. When evidence is inadequate, the system abstains rather than presenting an unsupported conclusion.

## Core capabilities

- **Document ingestion:** plain text, public web URLs, PDF, DOCX and TXT files, with extracted text and source locations.
- **Claim intelligence:** atomic claim extraction, checkworthiness heuristics, duplicate detection, semantic similarity suggestions and temporal consistency checks.
- **Evidence discovery:** concurrent search through SearXNG, with optional Brave Search and Google Fact Check Tools integrations.
- **Evidence ranking:** lexical matching, sentence embeddings, cosine similarity and persistent vector indexing.
- **Claim verification:** natural language inference, supporting and contradicting passages, quantity and date alignment, citation integrity and conservative verdict aggregation.
- **Investigation workspace:** authenticated accounts, searchable investigations, document history, asynchronous verification progress and persistent human reviews.
- **Reporting:** structured JSON evidence snapshots and printable reports that can be saved as PDF.
- **Reliable execution:** background workers, bounded retries, job recovery, caching, rate limiting, database migrations and automated integration tests.

## System architecture

```mermaid
flowchart TD
    U[Investigator] --> UI[Next.js workspace]
    UI --> API[FastAPI REST API]
    API --> DB[(PostgreSQL + pgvector)]
    API --> P[Document parsing and claim extraction]
    API --> Q[(Redis)]
    Q --> W[Celery verification worker]
    W --> S[Search providers]
    S --> R[Source retrieval]
    R --> E[Semantic evidence ranking]
    E --> N[Natural language inference]
    N --> C[Citation and scope validation]
    C --> V[Conservative verdict policy]
    V --> DB
    W --> DB
    DB --> API
    API --> UI
    UI --> H[Human review and report export]
```

The application uses a modular backend with separate asynchronous workers. PostgreSQL stores investigation records, documents, evidence and reviews; Redis coordinates background tasks, caching and rate limits. The frontend communicates with the backend through authenticated REST endpoints.

## Algorithms and verification methodology

| Component | Method | Purpose |
| --- | --- | --- |
| Claim extraction | Rule-based sentence and clause segmentation | Identify individual factual propositions while preserving source context |
| Checkworthiness | Linguistic and numeric heuristics | Prioritize potentially verifiable statements |
| Duplicate detection | Normalized SHA-256 fingerprints and Jaccard similarity | Detect repeated claims and suggest near duplicates |
| Semantic similarity | all-MiniLM-L6-v2 sentence embeddings | Identify related claims and evidence beyond exact word matches |
| Evidence ranking | Lexical overlap and cosine similarity | Prioritize passages relevant to the claim |
| Vector indexing | pgvector HNSW cosine index | Store and retrieve semantic evidence representations |
| Stance classification | DeBERTa natural language inference | Classify evidence as entailment, contradiction or neutral |
| Scope validation | Rule-based quantity, date and proposition alignment | Reduce misleading matches involving different facts or time periods |
| Citation integrity | SHA-256 hashes and exact excerpt offsets | Verify that quoted passages match retained evidence |
| Verdict aggregation | Rule-based evidence eligibility and source independence | Prevent unsupported conclusions and account for conflicting evidence |

### Hybrid evidence ranking

For retrieved evidence with semantic embeddings, the relevance score combines lexical coverage and cosine similarity:

```text
relevance = 0.4 × lexical_overlap + 0.6 × clipped_cosine_similarity
```

Lexical overlap measures the proportion of unique claim terms present in the evidence. Cosine similarity captures semantic relatedness. Without an encoder, ranking falls back to lexical overlap.

### Natural language inference

The verification engine compares each candidate evidence passage (premise) with the claim (hypothesis). A semantic relevance gate filters unrelated passages before the local DeBERTa model predicts entailment, contradiction or neutrality.

Candidate citations must pass integrity and scope checks. The system distinguishes candidate stance from final automated verdicts: model scores are not calibrated probabilities of factual truth.

Final automated support or contradiction requires independently validated calibration and eligible, reviewed sources. Until those requirements are met, the system conservatively returns insufficient evidence while exposing candidate findings for human investigation.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Database | PostgreSQL, pgvector, Alembic |
| Background processing | Celery, Redis |
| NLP and machine learning | PyTorch, Transformers, Sentence Transformers |
| Document processing | pypdf, python-docx, Beautiful Soup |
| Search | SearXNG, optional Brave Search and Google Fact Check Tools |
| Infrastructure | Docker Compose, Nginx, GitHub Actions |
| Testing | pytest, Playwright, live integration and recovery tests |

## Getting started

### Prerequisites

- Git
- Docker Engine or Docker Desktop with Docker Compose
- Python 3.12 recommended for downloading model artifacts
- Internet access for the initial model download, container builds and live evidence discovery

### Run the application with semantic verification

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install huggingface_hub
python backend/scripts/download_verification_models.py models

docker compose -f docker-compose.yml -f compose.verification.yml up --build -d
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1` instead.

The model download script retrieves pinned MiniLM and DeBERTa artifacts. The verification worker loads them locally without downloading weights during requests.

| Service | Local address |
| --- | --- |
| Investigation workspace | http://localhost:3000 |
| API documentation | http://localhost:8000/docs |
| API health endpoint | http://localhost:8000/health |

For development without semantic models, use `docker compose up --build -d`. Evidence retrieval remains available, but model-based stance verification requires the model-enabled worker.

### Investigate a claim

1. Register an account and create an investigation.
2. Paste text, submit a public URL or upload a supported document.
3. Extract claims and select a claim for evidence retrieval.
4. Inspect the retrieved sources, candidate stance, citations and scope warnings.
5. Record a human review and export the investigation's evidence report.

For example, the claim **Earth orbits the Sun** can be investigated by retrieving relevant sources and examining the passages that support it. Search results alone are not proof.

### Stop the application

```bash
docker compose -f docker-compose.yml -f compose.verification.yml down
```

Persistent database volumes are retained. Do not add `-v` unless you intentionally want to delete local data.

## Repository structure

```text
backend/
  app/
    api/          Authentication and investigation endpoints
    core/         Configuration and logging
    db/           Database models and sessions
    services/     Parsing, retrieval, ranking and verification
    workers/      Background processing and recovery
  migrations/     Alembic database migrations
  scripts/        Model downloads and evaluation utilities
  tests/          Backend tests
frontend/
  app/            Investigation workspace
  components/     Evidence presentation and reporting
  tests/          Browser integration tests
infra/            Search and reverse-proxy configuration
docs/             Deployment, reliability and verification documentation
ml/               Experimental classifier training utilities
.github/workflows/ Automated validation
```

## Testing and reliability

GitHub Actions validates backend behavior, frontend builds, semantic models, live search and verification, browser workflows, container execution and PostgreSQL backup restoration.

The browser integration exercises registration, investigation creation, text ingestion, evidence retrieval, human review, report export and persisted history retrieval.

For local backend testing, install the backend dependencies and pytest in a Python environment, then run `python -m pytest` from the backend directory. Integration tests may require the running services and downloaded models.

## Security and deployment

FactForge uses revocable bearer sessions, scrypt password hashing, account-scoped resource access, bounded document parsing, public-IP URL validation and authenticated request rate limiting. Application containers run without root privileges.

A restricted staging configuration provides a loopback-bound Nginx gateway and separate service credentials. See [staging deployment](docs/staging-deployment.md) and [storage reliability](docs/storage-reliability.md).

Public production deployment is intentionally restricted pending release validation and operational security requirements.

## Evaluation and limitations

FactForge is an evidence-assisted investigation tool, not an authority on factual truth.

- Retrieved sources can be unavailable, inaccurate, outdated or mutually dependent.
- Semantic relevance and NLI scores do not establish source credibility.
- Document extraction does not currently include OCR for scanned pages.
- Independent benchmark evaluation, neutral-inclusive calibration and source credibility validation are required before automated final verdicts can be approved.
- The experimental legacy text classifier was trained on synthetic demonstration data; its accuracy is not evidence of real-world misinformation detection performance.

Evaluation considers accuracy, contradiction precision and recall, coverage and calibration. See [verification release requirements](docs/verification-release-gates.md).

Human review remains essential for consequential conclusions.
