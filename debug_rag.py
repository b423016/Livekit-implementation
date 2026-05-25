"""Test the fixed extraction + ingestion pipeline."""
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 1. Read the PDF that was uploaded
import sqlite3
db = sqlite3.connect('res_speaker.db')
session_id = '41484ed1-3b00-43a9-a747-0dd25af571bc'
row = db.execute('SELECT raw_text, structured_chunks FROM resumes WHERE session_id = ?', (session_id,)).fetchone()
raw_text = row[0]
structured_json = row[1]

print("=" * 60)
print("Step 1: Test text-based chunking (split_text_into_chunks)")
print("=" * 60)

from app.rag import split_text_into_chunks, _extract_section_from_chunk
chunks = split_text_into_chunks(raw_text)
for i, c in enumerate(chunks):
    section, body = _extract_section_from_chunk(c)
    print(f"\nChunk {i}: section={section}")
    print(f"  Text: {body[:200]}")

print("\n\n" + "=" * 60)
print("Step 2: Test PDF structural extraction")
print("=" * 60)

if structured_json:
    import json
    struct_chunks = json.loads(structured_json)
    for i, c in enumerate(struct_chunks):
        print(f"\nChunk {i}: section={c['section']}")
        print(f"  Text: {c['text'][:200]}")
else:
    print("No structured_chunks stored — will use text-based chunking")

print("\n\n" + "=" * 60)
print("Step 3: Test re-extraction from actual PDF file")
print("=" * 60)

# Re-extract from a test to see what the FIXED extraction produces
# We'll simulate by using the raw text through the text chunker
from app.rag import split_text_into_chunks, _extract_section_from_chunk
chunks2 = split_text_into_chunks(raw_text)
sections_found = set()
for c in chunks2:
    section, _ = _extract_section_from_chunk(c)
    sections_found.add(section)
print(f"Sections found by text chunker: {sections_found}")

print("\n\n" + "=" * 60)
print("Step 4: Simulate search after re-ingestion")
print("=" * 60)

import chromadb
client = chromadb.PersistentClient(path='chroma_db')
collection = client.get_or_create_collection('resume_chunks')

# Delete old chunks for this session
old_results = collection.get(where={"session_id": session_id})
if old_results["ids"]:
    collection.delete(ids=old_results["ids"])
    print(f"Deleted {len(old_results['ids'])} old chunks")

# Re-ingest with text-based chunking (which respects known sections)
from app.rag import ingest_resume
ingest_resume(session_id, raw_text, None)  # Force text-based chunking

# Now test searches
new_results = collection.get(where={"session_id": session_id}, include=["documents", "metadatas"])
print(f"\nNew chunks stored: {len(new_results['ids'])}")
for i in range(len(new_results['ids'])):
    meta = new_results['metadatas'][i]
    doc = new_results['documents'][i]
    print(f"  Chunk {i}: section={meta.get('section','?')}, preview={doc[:100]}")

print("\n\nSearch test: 'projects'")
sr = collection.query(query_texts=["projects"], n_results=3, where={"session_id": session_id}, include=["documents","metadatas","distances"])
for j in range(len(sr['documents'][0])):
    d = sr['documents'][0][j]
    m = sr['metadatas'][0][j]
    dist = sr['distances'][0][j]
    print(f"  Result {j}: section={m.get('section','?')}, dist={dist:.4f}, text={d[:150]}")

print("\nSearch test: 'NF3-Pro chess'")
sr = collection.query(query_texts=["NF3-Pro chess"], n_results=3, where={"session_id": session_id}, include=["documents","metadatas","distances"])
for j in range(len(sr['documents'][0])):
    d = sr['documents'][0][j]
    m = sr['metadatas'][0][j]
    dist = sr['distances'][0][j]
    print(f"  Result {j}: section={m.get('section','?')}, dist={dist:.4f}, text={d[:150]}")
