"""Search-only test (separate process from ingest)."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import chromadb

client = chromadb.PersistentClient(path='chroma_db')
collection = client.get_or_create_collection('resume_chunks')

session_id = '41484ed1-3b00-43a9-a747-0dd25af571bc'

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
