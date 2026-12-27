# DocuMind
Ask questions about your PDFs and get answers with page citations.
**Features:** hybrid search (FAISS + BM25), refusal when unsupported, quiz generator, JWT + bcrypt login, chat history, retrieval evaluation.
**Flow:** PDF -> page-tagged chunks -> MiniLM embeddings -> MongoDB -> hybrid search -> LLM -> cited answer.

## Run (Windows)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    python app.py
Open http://localhost:5000. The first upload downloads the embedding model.
Mac/Linux: use `source .venv/bin/activate` and `cp`.
