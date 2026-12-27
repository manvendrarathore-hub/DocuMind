import json, os, secrets, datetime as dt
from functools import wraps
import bcrypt, jwt
from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, request, jsonify, g, Response
import rag

load_dotenv()
app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
if os.getenv("MONGO_URI"):
    from pymongo import MongoClient
    db = MongoClient(os.environ["MONGO_URI"])["documind"]
else:
    import mongomock                      # demo mode: data is lost on restart
    db = mongomock.MongoClient()["documind"]

def err(msg, code=400): return jsonify(error=msg), code

def auth(f):
    @wraps(f)
    def inner(*a, **k):
        try:
            g.user = jwt.decode(request.headers.get("Authorization", "")[7:], SECRET, algorithms=["HS256"])["sub"]
        except jwt.PyJWTError:
            return err("Please log in", 401)
        return f(*a, **k)
    return inner

@app.get("/")
def home(): return app.send_static_file("index.html")

@app.post("/api/<any(register,login):action>")
def account(action):
    d = request.get_json(silent=True) or {}
    email, pw = str(d.get("email", "")).strip().lower(), str(d.get("password", "")).encode()
    if "@" not in email or not 8 <= len(pw) <= 72: return err("Valid email and 8-72 character password needed")
    user = db.users.find_one({"email": email})
    if action == "register":
        if user: return err("Email already registered")
        db.users.insert_one({"email": email, "hash": bcrypt.hashpw(pw, bcrypt.gensalt())})
    elif not user or not bcrypt.checkpw(pw, user["hash"]):
        return err("Wrong email or password", 401)
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)
    return jsonify(token=jwt.encode({"sub": email, "exp": exp}, SECRET, algorithm="HS256"))

@app.get("/api/docs")
@auth
def docs():
    return jsonify([{"id": str(d["_id"]), "name": d["name"]} for d in db.docs.find({"user": g.user})])

@app.post("/api/docs")
@auth
def upload():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".pdf"): return err("Choose a PDF")
    try: chunks = rag.chunk_pdf(f.stream)
    except Exception: return err("Could not read this PDF")
    if not chunks: return err("No text found (scanned PDFs are not supported)")
    for c, v in zip(chunks, rag.embed([c["text"] for c in chunks])): c["vector"] = v.tolist()
    doc = db.docs.insert_one({"user": g.user, "name": f.filename}).inserted_id
    db.chunks.insert_many([{**c, "doc": f.filename, "doc_id": str(doc), "user": g.user} for c in chunks])
    return jsonify(id=str(doc))

@app.delete("/api/docs/<doc_id>")
@auth
def delete(doc_id):
    if ObjectId.is_valid(doc_id): db.docs.delete_one({"_id": ObjectId(doc_id), "user": g.user})
    db.chunks.delete_many({"doc_id": doc_id, "user": g.user})
    return jsonify(ok=True)

def user_chunks(doc_id):
    return list(db.chunks.find({"user": g.user, **({"doc_id": doc_id} if doc_id else {})}, {"_id": 0}))

@app.post("/api/ask")
@auth
def ask():
    d = request.get_json(silent=True) or {}
    q = str(d.get("question", "")).strip()[:500]
    if not q: return err("Type a question")
    hits = rag.search(q, user_chunks(d.get("doc_id")))
    try: out = rag.answer(q, hits)
    except Exception: return err("AI service failed or limit reached. Try again shortly.", 502)
    sources = [{"doc": h["doc"], "page": h["page"], "text": h["text"][:250]} for h in hits]
    user = g.user
    def stream():
        yield json.dumps({"sources": sources}) + "\n"
        text = ""
        try:
            for part in ([out] if isinstance(out, str) else out):
                text += part
                yield json.dumps({"text": part}) + "\n"
        except Exception:
            yield json.dumps({"text": " [Answer interrupted]"}) + "\n"
            return
        db.history.insert_one({"question": q, "answer": text, "sources": sources, "user": user})
    return Response(stream(), mimetype="application/x-ndjson")

@app.get("/api/history")
@auth
def history():
    return jsonify(list(db.history.find({"user": g.user}, {"_id": 0, "user": 0}))[-30:])

@app.post("/api/quiz")
@auth
def quiz():
    chunks = user_chunks((request.get_json(silent=True) or {}).get("doc_id"))
    if not chunks: return err("Upload a PDF first")
    try: return jsonify(rag.quiz(chunks))
    except Exception: return err("Quiz needs a working AI key. Try again.", 502)

if __name__ == "__main__":
    app.run(port=5000)
