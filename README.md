# Enterprise AI Knowledge Assistant

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red)
![RAG](https://img.shields.io/badge/RAG-FAISS-green)
![Tests](https://img.shields.io/badge/tests-pytest-yellow)
![License](https://img.shields.io/badge/license-MIT-blue)

A production-style RAG application that answers questions from uploaded PDF and
DOCX documents with source citations. It uses Groq as the primary LLM, OpenRouter
as an automatic fallback, Sentence Transformers for embeddings, FAISS for vector
search, and SQLite for conversation history.

## Live demo

Try the deployed application:

**[Open the Enterprise AI Knowledge Assistant](https://enterprise-ai-knowledge-assistant-ld7uvdwxjwloxfvxz2wcrz.streamlit.app/)**

Upload a PDF or DOCX document, ask a question, and review the answer's source
citation.

## What this project demonstrates

- Modular RAG architecture with document ingestion, retrieval, LLM providers,
  citations, and persistent conversation storage
- Groq primary provider with OpenRouter fallback and retry handling
- Grounded answers with filename, page/section, and excerpt citations
- SHA-256 duplicate detection, controlled chunking, prompt-injection defenses,
  and metadata compatibility checks
- Docker packaging, GitHub Actions CI, and Streamlit Community Cloud deployment
- Separation of configuration, services, database, vector storage, and UI

## Features

- PDF and DOCX upload with validation and SHA-256 duplicate detection
- Page/section-aware extraction and overlapping text chunks
- Lightweight Sentence Transformers embeddings
- Persisted FAISS vector search with metadata compatibility checks
- Groq primary provider with OpenRouter fallback and exponential retries
- Grounded answers with document filename, page/section, and excerpts
- Prompt-injection defenses and controlled context size
- SQLite conversations, messages, document metadata, and citations
- Streamlit SaaS-style interface with document and conversation management
- Docker and GitHub Actions CI

## Architecture

```mermaid
flowchart LR
    U[User] --> S[Streamlit UI]
    S --> D[Document Service]
    D --> X[PyMuPDF / python-docx]
    X --> C[Chunking]
    C --> E[Sentence Transformers]
    E --> F[FAISS]
    S --> R[RAG Pipeline]
    R --> F
    R --> P[Provider Manager]
    P --> G[Groq]
    P --> O[OpenRouter fallback]
    R --> DB[(SQLite)]
    R --> CI[Citations]
```

Embeddings map text into dense vectors. Similar questions have vectors near each
other in semantic space, so FAISS retrieves chunks by vector similarity. The
selected chunks are placed into a controlled prompt, and the LLM is instructed
to answer only from that context.

## Project structure

```text
enterprise-ai-knowledge-assistant/
├── app.py
├── src/
│   ├── config/          # centralized settings
│   ├── document_processor/
│   ├── embeddings/
│   ├── vector_store/
│   ├── llm/
│   ├── rag/
│   ├── citations/
│   ├── database/
│   ├── services/
│   └── utils/
├── tests/
├── docs/
├── .github/workflows/
├── Dockerfile
└── requirements.txt
```

## Screenshots

The screenshots below show the main workspace and the resume question-and-answer
flow:

### Main workspace

![Enterprise AI Knowledge Assistant main workspace](docs/screenshots/main-workspace.png)

### Question

![Resume uploaded and question entered in the chat input](docs/screenshots/question.png)

### Answer

![Generated answer with document source citations](docs/screenshots/answer.png)

## Local installation

Requirements: Python 3.11 or newer.

For an inch-by-inch Windows setup and deployment walkthrough, see
[LOCAL_SETUP_AND_DEPLOYMENT.md](LOCAL_SETUP_AND_DEPLOYMENT.md).

```powershell
python -m venv .venv
.\\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
New-Item -ItemType File .env
```

Add the following settings to `.env`:

```dotenv
GROQ_API_KEY=your_groq_api_key
OPENROUTER_API_KEY=your_openrouter_api_key
GROQ_MODEL=llama-3.1-8b-instant
OPENROUTER_MODEL=openai/gpt-4o-mini
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

The application can run without credentials for document indexing, but
answering questions requires Groq or OpenRouter. Never commit `.env`.

## API configuration

### Groq

1. Create a Groq API key.
2. Set `GROQ_API_KEY`.
3. Set `GROQ_MODEL` to a currently available Groq model.

### OpenRouter

1. Create an OpenRouter API key.
2. Set `OPENROUTER_API_KEY`.
3. Set `OPENROUTER_MODEL` to a currently available free-tier model.

The default model IDs are commonly available but should be verified in each
provider's current model catalog before deployment.

## Run locally

```powershell
streamlit run app.py
```

Open `http://localhost:8501`.

## Docker

```powershell
docker build -t enterprise-ai-knowledge-assistant .
docker run --rm -p 8501:8501 `
  -e GROQ_API_KEY="<key>" `
  -e OPENROUTER_API_KEY="<key>" `
  enterprise-ai-knowledge-assistant
```

Do not bake credentials into the image.

## Tests

```powershell
pytest --cov=src --cov-report=term-missing
ruff check app.py src tests
```

Tests use mocked providers and do not require live API keys.

## Streamlit Community Cloud deployment

1. Push the repository to GitHub.
2. Create a Streamlit Community Cloud app from the repository.
3. Set the main file to `app.py`.
4. Add `GROQ_API_KEY` and `OPENROUTER_API_KEY` in Streamlit Secrets.
   `GROQ_MODEL`, `OPENROUTER_MODEL`, and `EMBEDDING_MODEL` are optional;
   the app uses built-in defaults when they are not provided.
5. Deploy and test upload, RAG, fallback, citations, and conversation history.

Live demo: **[Enterprise AI Knowledge Assistant](https://enterprise-ai-knowledge-assistant-ld7uvdwxjwloxfvxz2wcrz.streamlit.app/)**

The complete deployment checklist is in
[LOCAL_SETUP_AND_DEPLOYMENT.md](LOCAL_SETUP_AND_DEPLOYMENT.md).

SQLite and local FAISS storage are suitable for a demo but are ephemeral on
Community Cloud. Use managed PostgreSQL/object storage and a managed vector
database for permanent multi-user production data.

## GitHub publishing

```powershell
git init
git add .
git commit -m "feat: build enterprise AI knowledge assistant"
git branch -M main
git remote add origin https://github.com/<user>/enterprise-ai-knowledge-assistant.git
git push -u origin main
```

## Future enhancements

- PostgreSQL repository implementation and authentication
- Managed vector database and durable document object storage
- OCR for scanned PDFs
- Role-based access control and per-user isolation
- Streaming responses and asynchronous indexing
- Observability dashboards and evaluation datasets

## Technical design

Read [docs/architecture.md](docs/architecture.md) for the technical design,
architecture diagram, ingestion flow, question-answer flow, security design,
failure handling, and production scaling plan.

## License

MIT. See [LICENSE](LICENSE).
