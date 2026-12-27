"""Usage: python evaluate.py notes.pdf questions.csv   (CSV columns: question,page)"""
import csv, sys, rag
chunks = rag.chunk_pdf(sys.argv[1])
for c, v in zip(chunks, rag.embed([c["text"] for c in chunks])): c["vector"] = v
rows = list(csv.DictReader(open(sys.argv[2], encoding="utf-8")))
hit, mrr = 0, 0.0
for r in rows:
    pages = [h["page"] for h in rag.search(r["question"], chunks)]
    if int(r["page"]) in pages:
        hit += 1; mrr += 1 / (pages.index(int(r["page"])) + 1)
print(f"Questions: {len(rows)}  Hit@5: {hit/len(rows):.0%}  MRR: {mrr/len(rows):.2f}")
