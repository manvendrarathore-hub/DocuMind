# DocuMind

Ask questions about your PDFs and get answers that show the page they came from.

## Features
- Upload text-based PDFs (up to 10 MB) by clicking or drag and drop
- Streaming answers with page citations and viewable source passages
- Hybrid search: meaning (FAISS) and keywords (BM25), merged with reciprocal rank fusion
- Replies "Not found in your documents" when nothing relevant is retrieved
- Quiz generator with scoring
- Accounts with bcrypt password hashing and JWT sessions
- Separate documents and chat history for each user
- Animated, mobile-friendly interface

## How it works
```mermaid
flowchart LR
  A[PDF] --> B[Page-tagged chunks] --> C[MiniLM embeddings] --> D[(MongoDB)]
  Q[Question] --> E[FAISS + BM25 search]
  D --> E --> F[LLM on Groq] --> G[Cited answer]
```

## Tech stack
| Part | Technology |
|---|---|
| Frontend | React (with htm, no build step), CSS |
| Backend | Python, Flask, Gunicorn |
| Retrieval | pypdf, fastembed (all-MiniLM-L6-v2), FAISS, BM25 |
| LLM | Groq API (default `openai/gpt-oss-20b`) |
| Database | MongoDB Atlas |

## Run locally (Windows PowerShell)
```powershell
git clone https://github.com/manvendrarathore-hub/DocuMind.git
cd DocuMind
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```
Open http://localhost:5000. The first upload downloads the embedding model.
On macOS or Linux, use `source .venv/bin/activate` and `cp`.

## Settings (`.env`)
| Name | Purpose |
|---|---|
| `GROQ_API_KEY` | Free key from console.groq.com. Without it, only the top passage is shown and quizzes are off |
| `GROQ_MODEL` | Model used for answers and quizzes |
| `MONGO_URI` | MongoDB connection string. If empty, data is lost on restart |
| `JWT_SECRET` | Long random text for signing logins |

Never commit `.env`.

## Evaluate retrieval
Create `questions.csv` with the columns `question,page`, then run:
```powershell
python evaluate.py notes.pdf questions.csv
```
It reports Hit@5 (right page in the top five) and MRR (how high it ranks). This measures retrieval, not the correctness of written answers.

## Deploy on Render
In Render, choose **New > Blueprint**, select this repository and enter `GROQ_API_KEY` and `MONGO_URI`. Allow Render to reach your database in Atlas Network Access. The free service sleeps when idle.

## Project structure
```
app.py             API, login and storage
rag.py             PDF chunking, search, LLM calls
static/index.html  React interface
evaluate.py        Retrieval evaluation
render.yaml        Deployment settings
```

## Limitations
- Scanned or image-only PDFs are not supported
- Each question is answered on its own, without earlier chat as context
- Passages from your PDFs are sent to Groq, so avoid private documents
- Free tiers have rate and memory limits

 Try it live: https://docu-mind-nine-kohl.vercel.app/

## Author
Manvendra Singh
