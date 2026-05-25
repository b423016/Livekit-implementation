"""Final test: re-ingest and verify search quality."""
import sys
sys.stdout.reconfigure(encoding='utf-8')

import sqlite3
import chromadb

# Clean slate
client = chromadb.PersistentClient(path='chroma_db')
collection = client.get_or_create_collection('resume_chunks')

session_id = '41484ed1-3b00-43a9-a747-0dd25af571bc'

# Delete old chunks
old = collection.get(where={"session_id": session_id})
if old["ids"]:
    collection.delete(ids=old["ids"])
    print(f"Deleted {len(old['ids'])} old chunks")

# Get raw text
db = sqlite3.connect('res_speaker.db')
raw_text = db.execute('SELECT raw_text FROM resumes WHERE session_id = ?', (session_id,)).fetchone()[0]

# Re-ingest using text-based chunking (forces fresh chunking)
from app.rag import ingest_resume
ingest_resume(session_id, raw_text, None)

# Verify stored chunks
stored = collection.get(where={"session_id": session_id}, include=["documents", "metadatas"])
print(f"\nStored {len(stored['ids'])} chunks:")
for i in range(len(stored['ids'])):
    sec = stored['metadatas'][i].get('section', '?')
    doc = stored['documents'][i]
    print(f"  {i}: [{sec}] {doc[:120]}")

print("\n" + "=" * 60)
print("SEARCH TESTS")
print("=" * 60)

queries = ["projects", "NF3-Pro chess", "work experience", "achievements", "education", "quant hedging terminal"]
for q in queries:
    print(f"\nQuery: '{q}'")
    sr = collection.query(
        query_texts=[q], n_results=3,
        where={"session_id": session_id},
        include=["documents", "metadatas", "distances"]
    )
    for j in range(len(sr['documents'][0])):
        m = sr['metadatas'][0][j]
        dist = sr['distances'][0][j]
        print(f"  #{j}: section={m.get('section','?')}, dist={dist:.4f}")
