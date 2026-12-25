# Local Setup and Deployment Guide

This guide takes an empty Windows workstation from Python installation through a
working local application, Docker container, GitHub repository, and Streamlit
Community Cloud deployment.

## 1. What this guide covers

The guide covers:

- Installing and verifying Python 3.11 or newer
- Creating a virtual environment
- Installing project dependencies
- Configuring Groq and OpenRouter credentials
- Running the application locally
- Uploading a document and testing a RAG question
- Running tests and lint checks
- Building and running the Docker container
- Publishing the repository to GitHub
- Deploying to Streamlit Community Cloud
- Testing the public deployment
- Understanding persistent-storage limitations

The application can index documents without API credentials, but a question
requires at least one working LLM provider.

---

## 2. Prerequisites

### 2.1 Required software

Install:

- Python 3.11 or newer
- Git
- A modern browser
- Optional: Docker Desktop

Confirm the tools:

```powershell
python --version
git --version
docker --version
```

`docker --version` is optional until the Docker section.

### 2.2 Required accounts and keys

For live answers, create:

- A Groq API key
- An OpenRouter API key

OpenRouter is the fallback provider. The application also supports running with
only Groq or only OpenRouter, but a fallback cannot work when only one provider
is configured.

Never commit API keys to Git or place them in Dockerfile instructions.

---

## 3. Obtain the project

If the project already exists in the current directory, skip the clone step.

```powershell
cd D:\Codebase
git clone https://github.com/<your-user>/enterprise-ai-knowledge-assistant.git
cd enterprise-ai-knowledge-assistant
```

Verify the project root:

```powershell
Get-ChildItem
```

You should see `app.py`, `requirements.txt`, `src`, `tests`, `docs`, and
`Dockerfile`.

---

## 4. Create and activate a virtual environment

From the project root:

```powershell
python -m venv .venv
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Activate:

```powershell
.\\.venv\\Scripts\\Activate.ps1
```

Confirm the active interpreter:

```powershell
python -c "import sys; print(sys.executable)"
python --version
```

The executable path should be inside `.venv`.

---

## 5. Install dependencies

Upgrade the package installer:

```powershell
python -m pip install --upgrade pip
```

Install project dependencies:

```powershell
python -m pip install -r requirements.txt
```

If installation fails:

1. Confirm Python is 3.11 or newer.
2. Confirm the virtual environment is active.
3. Close and reopen PowerShell.
4. Re-run `python -m pip install -r requirements.txt`.

The dependencies include Streamlit, OpenAI-compatible client support,
Sentence Transformers, FAISS, PyMuPDF, python-docx, pytest, and Ruff.

---

## 6. Configure local environment variables

Create `.env` from the example:

```powershell
Copy-Item .env.example .env
```

Open `.env`:

```powershell
notepad .env
```

Set the values:

```dotenv
GROQ_API_KEY=your_groq_key
OPENROUTER_API_KEY=your_openrouter_key
GROQ_MODEL=llama-3.1-8b-instant
OPENROUTER_MODEL=openai/gpt-4o-mini
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
DATABASE_PATH=data/app.db
FAISS_INDEX_PATH=data/faiss.index
FAISS_METADATA_PATH=data/faiss_metadata.json
MAX_UPLOAD_MB=20
CHUNK_SIZE=900
CHUNK_OVERLAP=150
TOP_K=4
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=2
```

Important:

- Do not add quotes around values unless the value itself requires them.
- Do not commit `.env`.
- Verify provider model IDs in each provider's current model catalog.
- The default model IDs are examples and can change.

The application loads `.env` through `python-dotenv`.

---

## 7. Run the application

Start Streamlit:

```powershell
streamlit run app.py
```

Or use:

```powershell
python -m streamlit run app.py
```

Open:

```text
http://localhost:8501
```

The terminal will show the exact URL. Stop the server with `Ctrl+C`.

---

## 8. Test the application locally

### 8.1 Verify startup

The page should show:

- Enterprise AI Knowledge Assistant title
- PDF/DOCX uploader
- Conversation sidebar
- Document sidebar
- Provider status

If startup fails:

1. Confirm `.env` exists.
2. Confirm `requirements.txt` was installed in the active environment.
3. Run `python -m streamlit run app.py`.
4. Read the first error from the terminal.

### 8.2 Upload a public test document

Use a public or sample PDF/DOCX. Do not upload confidential company documents.

1. Select the uploader.
2. Choose a PDF or DOCX.
3. Wait for `Indexed ... chunks`.
4. Confirm the document appears in the sidebar.

The application:

- Validates the filename and file size
- Calculates SHA-256
- Extracts text
- Creates overlapping chunks
- Generates embeddings
- Adds vectors to FAISS
- Stores document metadata in SQLite

### 8.3 Ask a grounded question

Ask a question whose answer appears in the uploaded document.

Expected behavior:

- A response is generated
- The provider name is shown
- Source cards show filename and page/section
- Supporting excerpts are displayed

Ask a question that is not in the document. The response should say the uploaded
documents do not contain enough information rather than fabricating an answer.

### 8.4 Test provider fallback

To test fallback:

1. Set an intentionally invalid `GROQ_API_KEY`.
2. Keep a valid `OPENROUTER_API_KEY`.
3. Restart Streamlit.
4. Ask a question.

Authentication errors are intentionally not treated as temporary failures.
For fallback testing, make Groq temporarily unavailable or use a provider mock
in tests. Do not intentionally expose credentials in logs.

---

## 9. Run automated tests

Run the full test suite:

```powershell
python -m pytest -q
```

Run coverage:

```powershell
python -m pytest --cov=src --cov-report=term-missing
```

Run lint:

```powershell
python -m ruff check app.py src tests
```

The tests use mocked provider calls and do not require live API keys.

---

## 10. Build and run Docker

Docker Desktop must be running.

Build the image:

```powershell
docker build -t enterprise-ai-knowledge-assistant .
```

Run with environment variables:

```powershell
docker run --rm -p 8501:8501 `
  -e GROQ_API_KEY="<groq-key>" `
  -e OPENROUTER_API_KEY="<openrouter-key>" `
  -e GROQ_MODEL="llama-3.1-8b-instant" `
  -e OPENROUTER_MODEL="openai/gpt-4o-mini" `
  enterprise-ai-knowledge-assistant
```

Open `http://localhost:8501`.

Do not use `--env-file .env` if the file may be copied into a shared shell
history or an image. For local Docker testing, `--env-file .env` is convenient:

```powershell
docker run --rm -p 8501:8501 --env-file .env enterprise-ai-knowledge-assistant
```

The Dockerfile does not copy credentials. `.dockerignore` excludes `.env`.

---

## 11. Publish to GitHub

### 11.1 Initialize Git

From the project root:

```powershell
git init
git branch -M main
git add .
git status
```

Review `git status`. Confirm `.env`, `data`, `.pytest_cache`, and cache folders
are not listed.

### 11.2 Create the first commit

```powershell
git commit -m "feat: build enterprise AI knowledge assistant"
```

### 11.3 Create a GitHub repository

Create a repository named:

```text
enterprise-ai-knowledge-assistant
```

Do not initialize it with README, `.gitignore`, or license content because the
project already contains those files.

### 11.4 Connect and push

```powershell
git remote add origin https://github.com/<your-user>/enterprise-ai-knowledge-assistant.git
git push -u origin main
```

If the repository already has a remote:

```powershell
git remote -v
git remote set-url origin https://github.com/<your-user>/enterprise-ai-knowledge-assistant.git
git push -u origin main
```

Confirm GitHub Actions runs successfully.

---

## 12. Deploy to Streamlit Community Cloud

### 12.1 Open Streamlit Community Cloud

1. Sign in with GitHub.
2. Select **Create app**.
3. Select the `enterprise-ai-knowledge-assistant` repository.
4. Select the `main` branch.
5. Set the main file to `app.py`.
6. Select the Python version supported by the repository.

### 12.2 Configure secrets

Open **Advanced settings → Secrets** and enter:

```toml
GROQ_API_KEY = "your_groq_key"
OPENROUTER_API_KEY = "your_openrouter_key"
GROQ_MODEL = "llama-3.1-8b-instant"
OPENROUTER_MODEL = "openai/gpt-4o-mini"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
```

The schema is available in:

```text
.streamlit/secrets.toml.example
```

Do not paste the real secrets into GitHub, README, or source code.

### 12.3 Deploy

1. Select **Deploy**.
2. Wait for dependency installation.
3. Open the generated public URL.
4. Confirm the application starts.

If dependency installation fails:

- Confirm `requirements.txt` is valid.
- Confirm Python package versions support the selected runtime.
- Read the deployment log from the first failing package.

### 12.4 Test the public deployment

Test in this exact order:

1. Open the public URL.
2. Confirm the application loads.
3. Upload a public sample PDF.
4. Confirm indexing succeeds.
5. Ask a question from the document.
6. Confirm provider and citation details appear.
7. Ask an out-of-context question.
8. Create a second conversation.
9. Switch conversations.
10. Delete a document.

For fallback testing, temporarily set Groq to an unavailable value and confirm
OpenRouter produces an answer. Restore valid Groq settings afterward.

---

## 13. Persistent-storage warning

The current application uses:

- SQLite at `data/app.db`
- FAISS at `data/faiss.index`
- Metadata at `data/faiss_metadata.json`
- Uploaded files in `data/uploads`

Streamlit Community Cloud may replace the filesystem on restart or redeploy.
Treat the current storage as demo/session storage, not permanent production
storage.

For permanent deployment:

- Replace SQLite with PostgreSQL or another managed database.
- Store uploaded files in S3, Azure Blob Storage, or another object store.
- Replace local FAISS files with a managed vector database or durable volume.
- Add authentication and per-user isolation.

Never upload confidential company documents to the public demo.

---

## 14. Troubleshooting

### `python` is not recognized

Reinstall Python with the **Add Python to PATH** option or use the full Python
executable path.

### PowerShell cannot activate the virtual environment

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again.

### `No module named streamlit`

The virtual environment is not active or dependencies were installed in another
Python environment. Re-run:

```powershell
python -m pip install -r requirements.txt
```

### `No secrets found`

This is normal for local execution without Streamlit secrets. Configure `.env`
instead. The application handles the absent Streamlit secrets file.

### Authentication error

Verify:

- The key is copied completely
- The key is not surrounded by accidental spaces
- The provider account is active
- The configured model ID exists

### Groq temporarily unavailable

The provider manager should use OpenRouter when the primary provider reports a
temporary failure, rate limit, connection failure, or server error.

### Empty or scanned PDF

PyMuPDF cannot extract text from scanned pages without OCR. The application
reports that OCR may be required.

### FAISS index incompatibility

The stored metadata model or dimension may differ from the configured embedding
model. Remove only the generated data files after backing up them, or configure
the original embedding model.

### Deployment starts locally but fails on Community Cloud

Check:

- `requirements.txt`
- Streamlit secrets
- Model IDs
- Deployment logs
- Ephemeral storage behavior

---

## 15. Final deployment checklist

- [ ] Python 3.11+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed
- [ ] `.env` configured locally
- [ ] Local app starts
- [ ] PDF/DOCX upload succeeds
- [ ] RAG answer succeeds
- [ ] Citation cards are shown
- [ ] Out-of-context question is handled safely
- [ ] Tests pass
- [ ] Ruff passes
- [ ] Docker build succeeds
- [ ] Docker container responds at port 8501
- [ ] GitHub repository is public or private as intended
- [ ] `.env` is not committed
- [ ] GitHub Actions passes
- [ ] Streamlit secrets are configured
- [ ] Public deployment responds
- [ ] Live fallback is tested
- [ ] Public demo URL is added to README
- [ ] Persistent-storage limitations are documented
